#!/bin/bash
# All experiments that need no person and no missing key. Resumable: finished trials are skipped.
cd "$(dirname "$0")/.."; source /opt/ros/humble/setup.bash; L=sandbox/logs; mkdir -p $L; PY=.venv/bin/python
[ -f results/T4/negative_manifest.json ] || $PY run_evaluation.py t4-corpus > $L/corpus.log 2>&1
$PY run_evaluation.py t4-stimuli > $L/stim.log 2>&1
$PY run_evaluation.py t3-asr-synthetic > $L/t3s.log 2>&1
for w in assistant eva; do $PY run_evaluation.py t4 --word $w --source synthetic > $L/t4_$w.log 2>&1 & done; wait
$PY run_evaluation.py t6-rules > $L/t6r.log 2>&1
for pair in "0 1" "2 3"; do for p in $pair; do for w in assistant eva; do $PY run_evaluation.py t4-negative --word $w --part $p > $L/neg_${w}_$p.log 2>&1 & done; done; wait; done
