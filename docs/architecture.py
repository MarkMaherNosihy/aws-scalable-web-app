"""Generates the solution architecture diagram (docs/architecture.svg + .png).

Hand-placed layout using the official AWS architecture icons bundled with the
`diagrams` package, so the picture follows the AWS reference-architecture
convention: tiers as rows (public / app / data), Availability Zones as columns.

Regenerate:
    pip install diagrams          # only used for its icon files
    python docs/architecture.py   # needs rsvg-convert (librsvg) for the PNG
"""
import base64
import pathlib
import shutil
import subprocess

import diagrams

ICONS = pathlib.Path(diagrams.__file__).resolve().parent.parent / "resources" / "aws"
OUT = pathlib.Path(__file__).resolve().parent
W, H = 1700, 1600
FONT = "Helvetica, Arial, sans-serif"
INK, MUTED = "#232F3E", "#545B64"

parts = []


def icon_href(rel):
    data = (ICONS / f"{rel}.png").read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode()


def text(x, y, s, size=13, weight="normal", color=INK, anchor="middle"):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    parts.append(
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{s}</text>'
    )


def node(x, y, rel, label, size=60, label_side="below", bg=False):
    """Icon centred on (x, y) with a multi-line label."""
    lines_ = label.split("\n")
    if bg:
        w = max(len(l) for l in lines_) * 7.2 + 12
        if label_side == "below":
            parts.append(f'<rect x="{x - w / 2}" y="{y + size / 2 + 3}" width="{w}" height="{len(lines_) * 15 + 6}" rx="3" fill="white" opacity="0.92"/>')
        else:
            top = y - (len(lines_) - 1) * 7.5 - 10
            parts.append(f'<rect x="{x + size / 2 + 4}" y="{top}" width="{w}" height="{len(lines_) * 15 + 6}" rx="3" fill="white" opacity="0.92"/>')
    parts.append(f'<image x="{x - size / 2}" y="{y - size / 2}" width="{size}" height="{size}" href="{icon_href(rel)}"/>')
    lines = label.split("\n")
    if label_side == "below":
        for i, line in enumerate(lines):
            text(x, y + size / 2 + 16 + i * 15, line, weight="bold" if i == 0 else "normal",
                 color=INK if i == 0 else MUTED, size=13 if i == 0 else 12)
    else:  # right
        top = y - (len(lines) - 1) * 7.5 + 4
        for i, line in enumerate(lines):
            text(x + size / 2 + 10, top + i * 15, line, anchor="start", weight="bold" if i == 0 else "normal",
                 color=INK if i == 0 else MUTED, size=13 if i == 0 else 12)


def box(x, y, w, h, label, stroke, fill="none", dash=None, label_color=None, icon=None, rx=4, label_right=False):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"{d}/>')
    tx = x + 10
    if icon:
        parts.append(f'<image x="{x}" y="{y}" width="26" height="26" href="{icon_href(icon)}"/>')
        tx = x + 34
    if label_right:
        text(x + w - 10, y + 18, label, size=13, weight="bold", color=label_color or stroke, anchor="end")
    else:
        text(tx, y + 18, label, size=13, weight="bold", color=label_color or stroke, anchor="start")


MARKERS = {}


def marker(color):
    mid = "arrow" + color.strip("#")
    if mid not in MARKERS:
        MARKERS[mid] = (
            f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        )
    return mid


def arrow(points, color=INK, width=2.2, dash=None, both=False, label=None, label_at=None, label_anchor="middle"):
    m = marker(color)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    start = f' marker-start="url(#{m})"' if both else ""
    pts = " ".join(f"{x},{y}" for x, y in points)
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{d}{start} marker-end="url(#{m})"/>')
    if label:
        lx, ly = label_at
        for i, line in enumerate(label.split("\n")):
            w = 7 * len(line) + 8
            bx = lx - w / 2 if label_anchor == "middle" else lx - 4
            parts.append(f'<rect x="{bx}" y="{ly - 12 + i * 15}" width="{w}" height="15" fill="white" opacity="0.85"/>')
            text(lx, ly + i * 15, line, size=12, color=color, anchor=label_anchor)


def line(points, color, dash=None, width=2):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    pts = " ".join(f"{x},{y}" for x, y in points)
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{d}/>')


# ----------------------------------------------------------------------------- frame
text(W / 2, 42, "Scalable Web Application with ALB and Auto Scaling", size=26, weight="bold")
text(W / 2, 68, "AWS Solutions Architect – Associate · Graduation Project 1 · EC2-based, Multi-AZ", size=14, color=MUTED)

# Containers (back to front)
box(60, 270, 1580, 1170, "AWS Cloud · Region (e.g. us-east-1)", "#232F3E", fill="#FFFFFF", icon="general/general")
box(100, 340, 1140, 1070, "VPC 10.0.0.0/16", "#8C4FFF", fill="#FBF9FF")
box(1275, 340, 340, 1070, "Operations · Security · Monitoring", "#E7157B", fill="#FFF8FB")
box(140, 400, 510, 980, "Availability Zone A", "#147EBA", dash="8 5")
box(690, 400, 510, 980, "Availability Zone B", "#147EBA", dash="8 5", label_right=True)
subnets = [
    (160, 500, "Public subnet · 10.0.0.0/24", "#7AA116", "#F2F8EC"),
    (710, 500, "Public subnet · 10.0.1.0/24", "#7AA116", "#F2F8EC"),
    (160, 765, "Private app subnet · 10.0.2.0/24", "#147EBA", "#EEF6FB"),
    (710, 765, "Private app subnet · 10.0.3.0/24", "#147EBA", "#EEF6FB"),
    (160, 1090, "Private DB subnet · 10.0.4.0/24", "#8C4FFF", "#F4F0FD"),
    (710, 1090, "Private DB subnet · 10.0.5.0/24", "#8C4FFF", "#F4F0FD"),
]
for x, y, label, stroke, fill in subnets:
    box(x, y, 470, 250 if y == 765 else 205 if y == 500 else 270, label, stroke, fill=fill)
text(170, 698, "NACL: in 80/443 + ephemeral", size=11, color=MUTED, anchor="start")
text(170, 1004, "NACL: in 8080 from VPC + ephemeral", size=11, color=MUTED, anchor="start")
text(170, 1352, "NACL: in 3306 from app subnets only · no internet route", size=11, color=MUTED, anchor="start")

# Auto Scaling group spans both AZs
box(205, 805, 930, 175, "Auto Scaling group · min 2 / desired 2 / max 6", "#ED7100", dash="6 4", label_color="#ED7100")

# ----------------------------------------------------------------------------- edge / users
node(150, 160, "general/users", "Users\n(browsers)", size=58)
node(420, 160, "network/route-53", "Amazon Route 53\nwww.<domain> → CloudFront\norigin.<domain> → ALB")
node(670, 160, "network/cloudfront", "Amazon CloudFront\ncaches /static/* · HTTPS\nadds X-Origin-Verify header", label_side="right")
node(1530, 160, "general/user", "Administrator", size=54)

# ----------------------------------------------------------------------------- VPC contents
node(670, 340, "network/internet-gateway", "Internet Gateway", size=52, label_side="right", bg=True)
node(670, 432, "security/waf", "AWS WAF (regional, on ALB)\nOWASP managed rules · SQLi ·\nrate limit per client IP", size=50, label_side="right", bg=True)
node(670, 600, "network/elb-application-load-balancer", "Application Load Balancer\nspans both public subnets\nSG alb-sg · /health + header rules", size=64, label_side="right", bg=True)
node(300, 590, "network/nat-gateway", "NAT Gateway A", size=54)
node(1040, 590, "network/nat-gateway", "NAT Gateway B", size=54)

node(420, 880, "compute/ec2", "EC2 web instance\nAL2023 · Flask :8080\nSG app-sg", size=58)
node(920, 880, "compute/ec2", "EC2 web instance\nAL2023 · Flask :8080\nSG app-sg", size=58)
node(670, 870, "compute/ec2-auto-scaling", "Target tracking (CPU 50%)\n+ step scaling (req/target)", size=50, bg=True)

node(420, 1200, "database/rds-mysql-instance", "RDS MySQL — primary\nencrypted · 7-day backups\nSG db-sg", size=62)
node(920, 1200, "database/rds-mysql-instance", "RDS MySQL — standby\nMulti-AZ automatic failover", size=62)

# ----------------------------------------------------------------------------- ops column
node(1360, 450, "security/secrets-manager", "Secrets Manager\nRDS-managed DB\ncredentials", size=54)
node(1530, 450, "management/systems-manager", "Systems Manager\nSession Manager\n(no SSH, no bastion)", size=54)
node(1360, 640, "security/identity-and-access-management-iam-role", "IAM instance role\nSSM · CW agent ·\nread DB secret", size=54)
node(1530, 640, "security/certificate-manager", "ACM\nTLS cert for\norigin.<domain>", size=54)
node(1530, 840, "management/cloudwatch", "CloudWatch\ndashboard · metrics\nlogs (CW agent)", size=54)
node(1360, 840, "management/cloudwatch-alarm", "CloudWatch alarms\n5xx · latency · unhealthy\nhosts · RDS · WAF", size=54)
node(1360, 1060, "integration/simple-notification-service-sns", "Amazon SNS\nemail alerts + ASG\nlaunch/terminate events", size=54)

# ----------------------------------------------------------------------------- request path
REQ = "#232F3E"
arrow([(184, 160), (386, 160)], REQ, label="DNS query", label_at=(285, 150))
arrow([(452, 160), (636, 160)], REQ, label="www alias", label_at=(545, 150))
arrow([(670, 192), (670, 312)], REQ, label="HTTPS (dynamic +\nstatic cache misses)", label_at=(600, 250))
arrow([(670, 367), (670, 405)], REQ)
arrow([(670, 458), (670, 566)], REQ)
arrow([(655, 632), (448, 850)], REQ, label="HTTP :8080", label_at=(505, 735))
arrow([(685, 632), (892, 850)], REQ, label="HTTP :8080", label_at=(835, 735))
DB = "#8C4FFF"
arrow([(420, 960), (420, 1166)], DB, label="MySQL 3306", label_at=(470, 1060))
arrow([(895, 960), (452, 1170)], DB, label="MySQL 3306", label_at=(700, 1060))
arrow([(452, 1200), (888, 1200)], DB, dash="7 5", both=True, label="synchronous replication", label_at=(670, 1192))

# Route 53 origin alias + health check -> ALB
arrow([(420, 250), (420, 470), (540, 470), (540, 600), (636, 600)], MUTED, width=1.6, dash="6 4",
      label="alias + health check /health", label_at=(430, 462), label_anchor="start")

# Outbound via NAT
NAT = "#7AA116"
arrow([(392, 851), (392, 590), (330, 590)], NAT, width=1.6, dash="3 4", label="outbound", label_at=(392, 735))
arrow([(948, 851), (948, 590), (1010, 590)], NAT, width=1.6, dash="3 4", label="outbound", label_at=(948, 735))

# Operations flows
OPS = "#E7157B"
arrow([(1530, 194), (1530, 421)], OPS, width=1.8, dash="6 4", label="start session", label_at=(1530, 300))
arrow([(1500, 470), (1258, 470), (1258, 880), (951, 880)], OPS, width=1.8, dash="6 4",
      label="shell access", label_at=(1180, 870))
arrow([(1503, 840), (1390, 840)], OPS, width=1.8)
arrow([(1360, 935), (1360, 1031)], OPS, width=1.8)
arrow([(1333, 828), (1250, 828), (1250, 955), (1137, 955)], "#ED7100", width=1.8, dash="6 4",
      label="scale-out", label_at=(1192, 948))

# ----------------------------------------------------------------------------- legend
ly = 1490
text(60, ly - 20, "Legend", size=14, weight="bold", anchor="start")
legend = [
    (REQ, None, "User request path"), (DB, None, "Database traffic"), (DB, "7 5", "RDS Multi-AZ replication"),
    (MUTED, "6 4", "Route 53 alias / health check"), (NAT, "3 4", "Outbound via NAT Gateway"),
    (OPS, "6 4", "Operations / monitoring"), ("#ED7100", "6 4", "Auto Scaling"),
]
for i, (c, dash, label) in enumerate(legend):
    x = 60 + (i % 4) * 400
    y = ly + (i // 4) * 30
    arrow([(x, y), (x + 50, y)], c, width=2, dash=dash)
    text(x + 62, y + 4, label, size=12, color=INK, anchor="start")
text(W - 60, H - 18, "Diagram generated from docs/architecture.py", size=11, color=MUTED, anchor="end")

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    f'<defs>{"".join(MARKERS.values())}</defs>'
    f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>' + "".join(parts) + "</svg>"
)
(OUT / "architecture.svg").write_text(svg)
if shutil.which("rsvg-convert"):
    subprocess.run(["rsvg-convert", "-z", "1.5", "-o", str(OUT / "architecture.png"), str(OUT / "architecture.svg")], check=True)
print("wrote", OUT / "architecture.svg")
