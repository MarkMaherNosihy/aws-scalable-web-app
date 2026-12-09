#!/usr/bin/env bash
# Deploy (or update) the stack.
# Usage: ./scripts/deploy.sh <alert-email> [stack-name] [region]
# Optional env vars: DOMAIN_NAME, HOSTED_ZONE_ID, CLOUDFRONT_CERT_ARN, HA_NAT=true|false
set -euo pipefail
EMAIL="${1:?usage: deploy.sh <alert-email> [stack-name] [region]}"
STACK="${2:-scalable-webapp}"
REGION="${3:-us-east-1}"
cd "$(dirname "$0")/.."

PARAMS=("AlertEmail=$EMAIL" "ProjectName=$STACK" "HighlyAvailableNat=${HA_NAT:-true}")
[[ -n "${DOMAIN_NAME:-}" ]] && PARAMS+=("DomainName=$DOMAIN_NAME" "HostedZoneId=${HOSTED_ZONE_ID:?set HOSTED_ZONE_ID too}")
[[ -n "${CLOUDFRONT_CERT_ARN:-}" ]] && PARAMS+=("CloudFrontCertificateArn=$CLOUDFRONT_CERT_ARN")

aws cloudformation validate-template --region "$REGION" \
  --template-body file://infrastructure/main.yaml >/dev/null

echo "Deploying stack '$STACK' to $REGION (takes ~20-30 min, mostly RDS Multi-AZ + CloudFront)..."
aws cloudformation deploy --region "$REGION" \
  --stack-name "$STACK" \
  --template-file infrastructure/main.yaml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides "${PARAMS[@]}" \
  --tags Project="$STACK"

aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[].[OutputKey,OutputValue]" --output table
echo "Remember to confirm the SNS subscription email sent to $EMAIL."
