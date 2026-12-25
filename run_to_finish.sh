#!/usr/bin/env bash
# Run the original frozen evaluator to completion and finalize only live results.
set -euo pipefail
cd "$(dirname "$0")"
# Prefer the exact originally documented server options when resources permit.
# Set LR7_LOW_MEMORY=1 only if the original server cannot run. See runtime_note.md.
if [[ "${LR7_LOW_MEMORY:-0}" == 1 ]]; then
    bash recover_memory.sh "$@"
else
    bash start.sh "$@"
fi
python finalize_lr7.py
