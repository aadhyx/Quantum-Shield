#!/usr/bin/env python3
"""Train/evaluate Phase 7 models from labelled JSONL episodes (labels remain external)."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from datetime import datetime

from qshield.features.schema import FeatureVector
from qshield.models.risk import RiskExample, chronological_four_way_split, train_risk_model, evaluate_risk_model


def load(path: Path):
    rows=[]
    with path.open(encoding="utf-8") as f:
        for i,line in enumerate(f,1):
            if not line.strip(): continue
            try:
                x=json.loads(line)
                rows.append(RiskExample(episode_id=x["episode_id"],group_id=x["group_id"],
                    workload_family=x["workload_family"],backend_version=x.get("backend_version"),timestamp=datetime.fromisoformat(x["timestamp"].replace("Z","+00:00")),
                    label=x["label"],feature_vector=FeatureVector.model_validate(x["feature_vector"]),
                    measurement_uncertainty=x.get("measurement_uncertainty")))
            except Exception as exc: raise ValueError(f"invalid row {i}: {exc}") from exc
    return tuple(rows)


def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True)
    p.add_argument("--model-kind",choices=["logistic","random_forest"],default="logistic")
    p.add_argument("--seed",type=int,default=20261129); args=p.parse_args()
    examples=load(Path(args.input)); split=chronological_four_way_split(examples)
    model=train_risk_model(split.train,split.calibration,model_kind=args.model_kind,seed=args.seed)
    result={"phase":"7","model":model.to_dict(),"group_boundaries":split.group_boundaries,
            "partition_counts":{k:len(getattr(split,k)) for k in ("train","calibration","validation","test")},
            "validation":evaluate_risk_model(model,split.validation),
            "final_test":evaluate_risk_model(model,split.test),
            "test_used_for_training_or_calibration":False,
            "note":"Final-test metrics are descriptive held-out results; no test-driven model or threshold changes are permitted."}
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"model_version":model.model_version,"counts":result["partition_counts"],
                      "validation":result["validation"],"final_test":result["final_test"]},indent=2))

if __name__=="__main__": main()
