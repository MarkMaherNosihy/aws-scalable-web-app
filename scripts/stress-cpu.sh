#!/usr/bin/env bash
# Push CPU to ~90% on every instance via Session Manager Run Command (no SSH)
# to demonstrate the CPU target tracking policy scaling the group out.
# Usage: ./scripts/stress-cpu.sh [minutes] [stack-name] [region]
set -euo pipefail
MINUTES="${1:-10}"; STACK="${2:-scalable-webapp}"; REGION="${3:-us-east-1}"
cd "$(dirname "$0")"
ASG="$(./outputs.sh AutoScalingGroupName "$STACK" "$REGION")"
CMD_ID=$(aws ssm send-command --region "$REGION" \
  --document-name AWS-RunShellScript \
  --targets "Key=tag:aws:autoscaling:groupName,Values=$ASG" \
  --parameters "commands=[\"stress-ng --cpu 0 --cpu-load 90 --timeout ${MINUTES}m >/dev/null 2>&1 &\"]" \
  --comment "CPU stress test for target tracking" \
  --query Command.CommandId --output text)
echo "Sent stress-ng to instances in $ASG (command $CMD_ID)."
echo "Watch scaling with:"
echo "  watch -n 15 \"aws autoscaling describe-auto-scaling-groups --region $REGION --auto-scaling-group-names $ASG --query 'AutoScalingGroups[0].[DesiredCapacity,length(Instances)]'\""
