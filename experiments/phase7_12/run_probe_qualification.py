#!/usr/bin/env python3
"""Qualify one diagnostic family from paired, held-out qualification episodes."""
import argparse,json
from pathlib import Path
from qshield.qualification.core import ProbeEpisode,qualify_probe
p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True)
p.add_argument("--qualification-id",required=True); p.add_argument("--minimum-groups",type=int,default=20)
a=p.parse_args(); rows=[]
for i,line in enumerate(Path(a.input).read_text(encoding="utf-8").splitlines(),1):
    if line.strip():
        try: rows.append(ProbeEpisode.model_validate_json(line))
        except Exception as exc: raise SystemExit(f"invalid row {i}: {exc}")
record=qualify_probe(tuple(rows),qualification_id=a.qualification_id,minimum_independent_groups=a.minimum_groups)
out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(record.model_dump_json(indent=2)+"\n",encoding="utf-8")
print(json.dumps({"status":record.status,"groups":record.independent_group_count,
                  "sensitivity":record.sensitivity.model_dump(),"specificity":record.specificity.model_dump()},indent=2))
