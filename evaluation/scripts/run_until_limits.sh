#!/bin/bash
# Groq answers until every free limit is used. Safe to rerun daily. (The 2026-12-27 T1 trials used OpenRouter, whose web search is billed.)
cd "$(dirname "$0")/.."; source /opt/ros/humble/setup.bash; L=sandbox/logs; mkdir -p $L; export EVA_BATCH_START=$(date -u +%Y-%m-%dT%H:%M:%S)
go(){ # backend, command...   repeats while the exit code asks for another try, at most 6 times without a new row
  local b=$1; shift; local idle=0 last=-1 n rc
  while [ $idle -lt 6 ]; do
    EVA_ANSWER_BACKEND=$b .venv/bin/python run_evaluation.py "$@" 2>&1 | grep -v ALSA >> $L/limits.log; rc=${PIPESTATUS[0]}
    n=$(cat results/T*/*_raw.jsonl | wc -l); [ "$n" = "$last" ] && idle=$((idle+1)) || idle=0; last=$n
    echo "== $(date +%H:%M) $b $* rc=$rc rows=$n" | tee -a $L/limits_summary.log
    [ $rc = 3 ] || return $rc
  done; return 3; }
# Human recordings (complete since 2026-12-28) replace the remaining synthetic trials.
go groq t2; for t in t1-handsfree t1-touch t1-ablation t3 t6; do go groq $t --source human; done
go groq t2b      # last: its handbook search uses the CPU, so it must not overlap the timed trials
echo "== finished $(date +%H:%M)" | tee -a $L/limits_summary.log
