#!/usr/bin/env bash
# Execute the commands of the local workflow against COMPLETE real summaries.
set -euo pipefail
export MLFLOW_DISABLE_TELEMETRY=true DO_NOT_TRACK=true
project="$(cd "$(dirname "$0")/.." && pwd)"
py="${PYTHON:-python}"
# Run only after all evaluation processes have exited.
cd "$project"
"$py" - <<'PY'
import finalize_lr7 as f
s={v:f.read(v) for v in f.FORMAL+f.DEV}
f.validate(s)
print("All 380 live episodes validated")
PY
mkdir -p final_results/ci_live
out=final_results/ci_live
{
 echo "Local execution of workflow commands (not a remote GitHub Actions run)."
 date -Is
 "$py" --version
 "$py" -m pip check
 "$py" -m pytest tests/ -q
} >"$out/pytest.log" 2>&1
for version in aa candidate fixed; do
  rc=0
  {
    echo "Actual live summaries: base vs $version"
    echo "Local execution of the gate command; not a remote CI job."
    "$py" gate.py eval/base/summary.json "eval/$version/summary.json" --report "$out/$version.md" || rc=$?
    echo "gate exit=$rc"
  } >"$out/$version.log" 2>&1
  "$py" - "$out/$version.md.json" "$rc" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); assert int(sys.argv[2])==int(d['status'] in ('FAIL','ERROR'))
print(d['status'], "CLI exit",sys.argv[2])
PY
done
