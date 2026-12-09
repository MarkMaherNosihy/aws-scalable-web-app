#!/usr/bin/env python3
"""Rebuild infrastructure/main.yaml from infrastructure/main.src.yaml.

The launch template user data embeds the files in app/ verbatim (heredocs), so
the stack is fully self-contained: no S3 bucket or Git clone needed at boot.
Run this after changing anything in app/ or main.src.yaml:

    python3 scripts/build_template.py
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = {
    "__REQUIREMENTS__": "app/requirements.txt",
    "__APP_PY__": "app/app.py",
    "__INDEX_HTML__": "app/templates/index.html",
    "__STYLE_CSS__": "app/static/style.css",
    "__LOGO_SVG__": "app/static/logo.svg",
}

out = []
for line in (ROOT / "infrastructure/main.src.yaml").read_text().splitlines():
    key = line.strip()
    if key in FILES:
        indent = line[: len(line) - len(line.lstrip())]
        body = (ROOT / FILES[key]).read_text().rstrip("\n")
        if "${" in body:
            raise SystemExit(f"{FILES[key]} contains '${{' which would break Fn::Sub")
        out += [(indent + l) if l.strip() else "" for l in body.splitlines()]
    else:
        out.append(line)
(ROOT / "infrastructure/main.yaml").write_text("\n".join(out) + "\n")
print("wrote infrastructure/main.yaml")
