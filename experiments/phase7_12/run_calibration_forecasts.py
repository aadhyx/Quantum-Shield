#!/usr/bin/env python3
"""Run as-of calibration forecasting baselines against one resource/property."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from datetime import datetime
from qshield.contracts.models import CalibrationSnapshot
from qshield.models.forecasting import forecast_property

p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True)
p.add_argument("--backend",required=True); p.add_argument("--resource",required=True); p.add_argument("--property",required=True)
p.add_argument("--prediction-time",required=True); p.add_argument("--horizon-seconds",type=float,default=3600)
a=p.parse_args()
rows=[]
for i,line in enumerate(Path(a.input).read_text(encoding="utf-8").splitlines(),1):
    if line.strip():
        try: rows.append(CalibrationSnapshot.model_validate_json(line))
        except Exception as exc: raise SystemExit(f"invalid calibration row {i}: {exc}")
t=datetime.fromisoformat(a.prediction_time.replace("Z","+00:00"))
forecasts=forecast_property(rows,backend_name=a.backend,resource_id=a.resource,property_name=a.property,
                            prediction_time=t,horizon_seconds=a.horizon_seconds)
out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps([x.__dict__ if hasattr(x,"__dict__") else {k:getattr(x,k).isoformat() if isinstance(getattr(x,k),datetime) else getattr(x,k) for k in x.__slots__} for x in forecasts],default=str,indent=2)+"\n")
print(out)
