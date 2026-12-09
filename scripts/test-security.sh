#!/usr/bin/env bash
# Verifies the security controls in front of the application.
# Usage: ./scripts/test-security.sh [stack-name] [region]
set -uo pipefail
STACK="${1:-scalable-webapp}"; REGION="${2:-us-east-1}"
cd "$(dirname "$0")"
URL="$(./outputs.sh WebsiteUrl "$STACK" "$REGION")"
ALB="$(./outputs.sh LoadBalancerDnsName "$STACK" "$REGION")"
pass=0; fail=0
check() { # name expected actual
  if [[ "$2" == "$3" ]]; then echo "PASS  $1 (HTTP $3)"; ((pass++)); else echo "FAIL  $1 (expected $2, got $3)"; ((fail++)); fi
}
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }

check "Site reachable through CloudFront"          200 "$(code "$URL/")"
check "Static asset served (cacheable)"             200 "$(code "$URL/static/style.css")"
check "HTTP redirected to HTTPS at CloudFront"      301 "$(code "${URL/https:/http:}/")"
check "Direct ALB access blocked (no origin header)" 403 "$(code -k -L "http://$ALB/")"
check "WAF blocks SQL injection"                    403 "$(code "$URL/?id=1%27%20OR%20%271%27%3D%271")"
check "WAF blocks XSS"                              403 "$(code "$URL/?q=%3Cscript%3Ealert(1)%3C%2Fscript%3E")"
check "WAF blocks path traversal (Linux rules)"     403 "$(code "$URL/?file=../../etc/passwd")"

echo "Cache check (second request should be a CloudFront Hit):"
curl -sI "$URL/static/style.css" >/dev/null
curl -sI "$URL/static/style.css" | grep -i '^x-cache' || true
echo "$pass passed, $fail failed"; [[ $fail -eq 0 ]]
