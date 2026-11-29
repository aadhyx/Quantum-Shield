#!/usr/bin/env python3
"""Build an independent simulation/hardware audit sampling manifest from labelled candidates."""
import argparse,json
from pathlib import Path
from qshield.evaluation.sentinel import SentinelCandidate,run_sentinel_audit
p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True)
p.add_argument("--mode",choices=["simulation_all","hardware_random_audit"],default="simulation_all")
p.add_argument("--bypassed-rate",type=float,default=1.0); p.add_argument("--escalated-rate",type=float,default=1.0)
p.add_argument("--seed",type=int,default=20261129); a=p.parse_args()
rows=tuple(SentinelCandidate.model_validate_json(line) for line in Path(a.input).read_text(encoding="utf-8").splitlines() if line.strip())
result=run_sentinel_audit(rows,mode=a.mode,bypassed_audit_rate=a.bypassed_rate,
                          escalated_audit_rate=a.escalated_rate,seed=a.seed)
out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
payload={"sampling_mode":a.mode,"planned_candidates":result.planned_candidates,
         "audited_candidates":result.audited_candidates,"observations":[x.model_dump(mode="json") for x in result.observations],
         "metrics":result.metrics,"caveats":result.caveats,"seed":a.seed}
out.write_text(json.dumps(payload,sort_keys=True,indent=2,allow_nan=False)+"\n")
print(json.dumps({"audited":result.audited_candidates,"metrics":result.metrics},indent=2))
