#!/usr/bin/env bash
# Print one stack output. Usage: ./scripts/outputs.sh <OutputKey> [stack-name] [region]
set -euo pipefail
aws cloudformation describe-stacks --region "${3:-us-east-1}" --stack-name "${2:-scalable-webapp}" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
