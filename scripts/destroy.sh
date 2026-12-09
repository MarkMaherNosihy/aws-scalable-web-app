#!/usr/bin/env bash
# Deletes the stack. RDS takes a final snapshot (DeletionPolicy: Snapshot).
# Usage: ./scripts/destroy.sh [stack-name] [region]
set -euo pipefail
STACK="${1:-scalable-webapp}"; REGION="${2:-us-east-1}"
read -r -p "Delete stack '$STACK' in $REGION? [y/N] " ok; [[ "$ok" == [yY] ]] || exit 1
aws cloudformation delete-stack --region "$REGION" --stack-name "$STACK"
echo "Deleting (~15-20 min)..."
aws cloudformation wait stack-delete-complete --region "$REGION" --stack-name "$STACK"
echo "Stack deleted. The final RDS snapshot is kept and billed until you delete it:"
aws rds describe-db-snapshots --region "$REGION" --snapshot-type manual \
  --query "DBSnapshots[?starts_with(DBSnapshotIdentifier, '${STACK}')].DBSnapshotIdentifier" --output text || true
