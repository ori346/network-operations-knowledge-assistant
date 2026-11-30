#!/usr/bin/env bash
# Run the lm-eval telecom MCQ tasks against an OpenAI-compatible chat endpoint
# (e.g. the llama-server container from serving/llama-server).
#
# Usage:
#   ./run_lm_eval.sh [base_url] [model]
#   BASE_URL=http://llama-server:8080 MODEL_NAME=gpt-oss-20b ./run_lm_eval.sh
#
# Writes lm-eval results under eval-results/lm-eval/ for evals-gate.
set -euo pipefail

BASE_URL="${1:-${BASE_URL:-http://localhost:8080}}"
MODEL="${2:-${MODEL_NAME:-gpt-oss-20b}}"
OUTPUT_DIR="${OUTPUT_DIR:-eval-results/lm-eval}"

cd "$(dirname "$0")"
mkdir -p "$OUTPUT_DIR"

uv run --group runners lm_eval \
  --model local-chat-completions \
  --model_args "base_url=${BASE_URL}/v1/chat/completions,model=${MODEL}" \
  --tasks telecom_qa,oranbench_qa \
  --include_path tasks \
  --output_path "$OUTPUT_DIR" \
  --log_samples

echo "lm-eval results written to $OUTPUT_DIR"
