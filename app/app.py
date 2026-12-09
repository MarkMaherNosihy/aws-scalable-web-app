"""Demo web application for the Scalable Web Application on AWS project.

Runs on every EC2 instance in the Auto Scaling group (Gunicorn on port 8080,
behind the Application Load Balancer). It shows which instance / Availability
Zone served the request and records each visit in the Multi-AZ RDS MySQL
database, so load balancing, scaling and database failover are visible.

Database credentials are never stored on the instance: they are read from the
Secrets Manager secret that RDS manages (ManageMasterUserPassword).
"""
import json
import logging
import os
import time
import urllib.request

import boto3
import pymysql
from flask import Flask, jsonify, render_template

app = Flask(__name__, static_folder="static", template_folder="templates")
# Static assets are cached by CloudFront under /static/* (1 day).
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("webapp")

REGION = os.environ.get("AWS_REGION", "us-east-1")
DB_HOST = os.environ.get("DB_HOST", "")
DB_NAME = os.environ.get("DB_NAME", "appdb")
DB_SECRET_ARN = os.environ.get("DB_SECRET_ARN", "")


def imds(path):
    """Read instance metadata using IMDSv2 (IMDSv1 is disabled on the instances)."""
    try:
        token_req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
        )
        token = urllib.request.urlopen(token_req, timeout=1).read().decode()
        req = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/" + path,
            headers={"X-aws-ec2-metadata-token": token},
        )
        return urllib.request.urlopen(req, timeout=1).read().decode()
    except Exception:  # noqa: BLE001 - metadata is informational only
        return "unknown"


INSTANCE = {
    "id": imds("instance-id"),
    "az": imds("placement/availability-zone"),
    "private_ip": imds("local-ipv4"),
    "type": imds("instance-type"),
}

_creds_cache = {"value": None, "fetched_at": 0.0}


def db_credentials(force_refresh=False):
    """Fetch (and cache for 5 minutes) the RDS-managed secret."""
    stale = time.time() - _creds_cache["fetched_at"] > 300
    if force_refresh or stale or _creds_cache["value"] is None:
        client = boto3.client("secretsmanager", region_name=REGION)
        secret = client.get_secret_value(SecretId=DB_SECRET_ARN)
        _creds_cache["value"] = json.loads(secret["SecretString"])
        _creds_cache["fetched_at"] = time.time()
    return _creds_cache["value"]


def db_connect():
    def _connect(creds):
        return pymysql.connect(
            host=DB_HOST,
            user=creds["username"],
            password=creds["password"],
            database=DB_NAME,
            connect_timeout=3,
            autocommit=True,
        )

    try:
        return _connect(db_credentials())
    except pymysql.err.OperationalError as exc:
        # 1045 = access denied -> the secret may have been rotated; retry once.
        if exc.args and exc.args[0] == 1045:
            return _connect(db_credentials(force_refresh=True))
        raise


def record_visit():
    """Insert a visit row and return (total_visits, recent_visits)."""
    conn = db_connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """CREATE TABLE IF NOT EXISTS visits (
                       id BIGINT AUTO_INCREMENT PRIMARY KEY,
                       instance_id VARCHAR(32) NOT NULL,
                       availability_zone VARCHAR(32) NOT NULL,
                       visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                   )"""
            )
            cur.execute(
                "INSERT INTO visits (instance_id, availability_zone) VALUES (%s, %s)",
                (INSTANCE["id"], INSTANCE["az"]),
            )
            cur.execute("SELECT COUNT(*) FROM visits")
            total = cur.fetchone()[0]
            cur.execute(
                "SELECT instance_id, availability_zone, visited_at "
                "FROM visits ORDER BY id DESC LIMIT 5"
            )
            recent = cur.fetchall()
        return total, recent
    finally:
        conn.close()


@app.after_request
def add_headers(response):
    response.headers["X-Served-By"] = INSTANCE["id"]
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if not response.headers.get("Cache-Control"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/")
def index():
    db = {"ok": False, "total": None, "recent": [], "error": None}
    try:
        db["total"], db["recent"] = record_visit()
        db["ok"] = True
    except Exception as exc:  # noqa: BLE001 - page must render during a DB failover
        log.warning("database unavailable: %s", exc)
        db["error"] = type(exc).__name__
    return render_template("index.html", instance=INSTANCE, db=db, db_host=DB_HOST)


@app.route("/health")
def health():
    """Liveness check used by the ALB target group and Route 53.

    Deliberately does NOT touch the database: an RDS failover must not make
    the load balancer mark every instance unhealthy and replace them.
    """
    return jsonify(status="ok", instance=INSTANCE["id"]), 200


@app.route("/db-health")
def db_health():
    try:
        conn = db_connect()
        conn.ping()
        conn.close()
        return jsonify(database="reachable", host=DB_HOST), 200
    except Exception as exc:  # noqa: BLE001
        return jsonify(database="unreachable", error=type(exc).__name__), 503


@app.route("/api/info")
def info():
    return jsonify(instance=INSTANCE, region=REGION)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
