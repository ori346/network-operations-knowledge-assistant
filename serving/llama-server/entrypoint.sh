#!/usr/bin/env bash
# Entrypoint for the llama-server container.
#
# Serves the GGUF model at MODEL_PATH on PORT with an OpenAI-compatible API.
# If MODEL_URL is set and the model is not present locally, downloads it first
# (the bootstrap fetch-artifacts job normally pre-populates a shared volume).
set -euo pipefail

MODEL_PATH="${MODEL_PATH:-/models/gpt-oss-20b.gguf}"
MODEL_URL="${MODEL_URL:-}"
HF_TOKEN="${HF_TOKEN:-}"
PORT="${PORT:-8080}"
CTX_SIZE="${CTX_SIZE:-8192}"
THREADS="${THREADS:-$(nproc)}"

if [[ ! -f "$MODEL_PATH" ]]; then
    if [[ -z "$MODEL_URL" ]]; then
        echo "ERROR: $MODEL_PATH not found and MODEL_URL is not set." >&2
        echo "Run 'python -m bootstrap fetch-artifacts' or set MODEL_URL." >&2
        exit 1
    fi
    echo "Downloading model from $MODEL_URL ..."
    mkdir -p "$(dirname "$MODEL_PATH")"
    curl_args=(--fail --location --progress-bar)
    # HuggingFace URLs need a bearer token; public mirrors download anonymously.
    [[ -n "$HF_TOKEN" ]] && curl_args+=(-H "Authorization: Bearer $HF_TOKEN")
    curl "${curl_args[@]}" -o "$MODEL_PATH" "$MODEL_URL"
fi

exec llama-server \
    --host 0.0.0.0 \
    --port "$PORT" \
    --model "$MODEL_PATH" \
    --ctx-size "$CTX_SIZE" \
    --threads "$THREADS" \
    --jinja
