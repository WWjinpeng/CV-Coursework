#!/usr/bin/env bash
# Start in the foreground, using private loopback only. No changes to an existing service.
set -euo pipefail
: "${MODEL:?Set MODEL to the language GGUF path}"
: "${MMPROJ:?Set MMPROJ to the vision F16 GGUF path}"
exec "${LLAMA_SERVER:-llama-server}" --model "$MODEL" --mmproj "$MMPROJ" \
  --host 127.0.0.1 --port 31674 --offline --no-webui -c 8192 -np 1 -ngl 99 -fa on \
  --cache-ram 0 --image-min-tokens 64 --image-max-tokens 1024 \
  --chat-template-kwargs '{"enable_thinking":false}'
