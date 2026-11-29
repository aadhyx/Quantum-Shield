from datetime import timedelta

from qshield.contracts.models import CalibrationSnapshot, EvidenceOrigin, EvidenceProvenance
from qshield.models.forecasting import forecast_property, summarize_forecast_errors


def _record(now, provenance, sid, value, offset, backend="backend-a", resource="qubit:1", status="OBSERVED"):
    return CalibrationSnapshot(snapshot_id=sid,backend_name=backend,property_name="T1",resource_id=resource,
        value=value if status=="OBSERVED" else None,unit="us",
        property_timestamp=now-timedelta(seconds=offset+5),snapshot_timestamp=now-timedelta(seconds=offset+4),
        retrieved_at=now-timedelta(seconds=offset+3),missing_status=status,provenance=provenance)


def test_forecast_filters_wrong_resource_future_and_missing(now,provenance):
    rows=[_record(now,provenance,"a",100,40),
          _record(now,provenance,"wrong",900,10,resource="qubit:8"),
          _record(now,provenance,"wrong-backend",800,10,backend="backend-b"),
          _record(now,provenance,"missing",None,8,status="NOT_EXPOSED")]
    future=_record(now,provenance,"future",120,2).model_copy(update={"retrieved_at":now+timedelta(seconds=2)})
    rows.append(future)
    out=forecast_property(rows,backend_name="backend-a",resource_id="qubit:1",property_name="T1",
                          prediction_time=now,horizon_seconds=60)
    assert [r.method for r in out]==["persistence","rolling_mean","linear_trend"]
    assert out[0].value==100
    assert out[0].support_count==1
    assert out[2].status=="INSUFFICIENT_HISTORY"


def test_forecast_errors_are_future_snapshot_metrics():
    summary=summarize_forecast_errors([(1,2),(3,3)])
    assert summary["n"]==2 and summary["mae"]==.5 and summary["rmse"]==2**-0.5
