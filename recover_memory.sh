#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
model="${1:-../weights/model.gguf}"
binary="${2:-../llama-b12919/llama-server}"
mkdir -p runs
printf '%s  %s\n' '2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e' "$model" | sha256sum -c
"$binary" -m "$model" --alias Qwen/Qwen3-4B-Instruct-2507 --host 127.0.0.1 --port 8080 -ngl 0 -c 16384 -np 1 -t 6 -tb 7 --poll 0 --poll-batch 0 --cache-ram 0 --no-repack --load-mode mmap -ub 128 --no-warmup --no-kv-unified --cache-prompt --jinja > runs/server.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for n in $(seq 1 90); do
 if curl -fsS --noproxy '*' http://127.0.0.1:8080/health >/dev/null 2>&1; then break; fi
 kill -0 "$pid"
 sleep 1
done
python eval.py --version all --runs 3
