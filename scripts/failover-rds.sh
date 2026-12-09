#!/usr/bin/env bash
# Forces a Multi-AZ failover (reboot with failover) to prove database HA.
# Usage: ./scripts/failover-rds.sh [stack-name] [region]
set -euo pipefail
STACK="${1:-scalable-webapp}"; REGION="${2:-us-east-1}"
cd "$(dirname "$0")"
DB="$(./outputs.sh DatabaseIdentifier "$STACK" "$REGION")"
az() { aws rds describe-db-instances --region "$REGION" --db-instance-identifier "$DB" \
        --query 'DBInstances[0].[AvailabilityZone,SecondaryAvailabilityZone]' --output text; }
echo "Before: primary/secondary AZ = $(az)"
aws rds reboot-db-instance --region "$REGION" --db-instance-identifier "$DB" --force-failover >/dev/null
echo "Failover started at $(date -u +%T). Keep refreshing the website: the web tier stays up,"
echo "the DB card shows 'unavailable' for ~1-2 minutes, then recovers."
aws rds wait db-instance-available --region "$REGION" --db-instance-identifier "$DB"
echo "Completed at $(date -u +%T). After: primary/secondary AZ = $(az)"
