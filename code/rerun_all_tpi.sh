#!/bin/sh
# Re-solve every transition used in the paper on one code version: OG-Core worktree ~/OG-Core-runs (branch
# ageing-lab-runs = fixper-arg + the dense-retry fix, OG-Core PR #1294) and OG-JPN branch ageing-lab.
# NOTE: the two 10 percent benefit-cut runs stay unconverged after this script; run code/resolve_rr90_dense.py after it.
# Sequential, low priority, behind the heavy-job lock. Usage: sh code/rerun_all_tpi.sh
mkdir "$HOME/.heavy-job.lock" || exit 1
trap 'rmdir "$HOME/.heavy-job.lock"' EXIT
LOG="$HOME/ageing-lab/output/runs/rerun.log"
export OGJPN_RUN_DIR="$HOME/ageing-lab/output/runs" PYTHONPATH="$HOME/OG-Core-runs:$HOME/OG-JPN"
echo "OG-Core $(git -C "$HOME/OG-Core-runs" rev-parse --short HEAD) OG-JPN $(git -C "$HOME/OG-JPN" rev-parse --short HEAD)" >>"$LOG"
cd "$HOME/OG-JPN" || exit 1
for s in examples/analysis_retirement_age_tpi.py examples/analysis_consumption_tax_tpi.py \
         examples/analysis_replacement_rate_tpi.py scripts/closure_experiment.py; do
  nice -n 15 conda run --no-capture-output -n ogcore-dev python "$s" >>"$LOG" 2>&1
  echo "=== $s exit $?" >>"$LOG"
done
