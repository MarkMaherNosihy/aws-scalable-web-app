#!/usr/bin/env bash
# Generate HTTP load against the CloudFront URL to exercise ALB + step scaling.
# Usage: ./scripts/load-test.sh [duration-seconds] [concurrency] [stack-name] [region]
set -euo pipefail
DURATION="${1:-600}"; CONCURRENCY="${2:-50}"; STACK="${3:-scalable-webapp}"; REGION="${4:-us-east-1}"
cd "$(dirname "$0")"
URL="$(./outputs.sh WebsiteUrl "$STACK" "$REGION")/"
echo "Load testing $URL for ${DURATION}s with $CONCURRENCY workers"
if command -v hey >/dev/null; then
  hey -z "${DURATION}s" -c "$CONCURRENCY" "$URL"
else
  echo "('hey' not found - falling back to curl workers; install hey for latency stats)"
  end=$((SECONDS + DURATION))
  for _ in $(seq "$CONCURRENCY"); do
    ( while (( SECONDS < end )); do curl -s -o /dev/null "$URL"; done ) &
  done
  wait
fi
