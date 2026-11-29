#!/usr/bin/env python3
"""Validation-only threshold choice followed by frozen test evaluation and B1-B5."""
import argparse,json
from pathlib import Path
from qshield.policy.evaluation import PolicyEpisode,compare_b1_to_b5
p=argparse.ArgumentParser(); p.add_argument("--validation",required=True); p.add_argument("--test",required=True)
p.add_argument("--diagnostic-family",required=True); p.add_argument("--target-recall",type=float,default=.90)
p.add_argument("--output",required=True); a=p.parse_args()
def load(path):
    return tuple(PolicyEpisode.model_validate_json(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip())
val,test=load(a.validation),load(a.test)
if {x.group_id for x in val} & {x.group_id for x in test}: raise SystemExit("validation/test group leakage detected")
if max(x.timestamp for x in val) >= min(x.timestamp for x in test): raise SystemExit("test must be strictly later than validation")
report=compare_b1_to_b5(val,test,diagnostic_family=a.diagnostic_family,target_recall=a.target_recall)
out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))
