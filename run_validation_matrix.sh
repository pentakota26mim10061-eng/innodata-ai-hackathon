#!/usr/bin/env bash
set -euo pipefail

TASKS_DIR="${1:-./generated_tasks}"
LOGS_DIR="${2:-./validation_logs}"
mkdir -p "$LOGS_DIR"

for task_path in "$TASKS_DIR"/task_*; do
  task_name=$(basename "$task_path")
  echo "=== Validating $task_name (nop -> expect 0.0) ==="
  harbor run -p "$task_path" -a nop -k 1 -o "$LOGS_DIR/${task_name}_nop" --no-delete -y

  echo "=== Validating $task_name (oracle -> expect 1.0) ==="
  harbor run -p "$task_path" -a oracle -k 1 -o "$LOGS_DIR/${task_name}_oracle" --no-delete -y
done

echo "Validation matrix complete. Logs saved to $LOGS_DIR"
