"""Versioned, lineage-preserving feature contracts for Phase 6."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class FeatureFamily(StrEnum):
    WORKLOAD = "workload"
    CALIBRATION = "calibration"
    FRESHNESS = "freshness"
    SENSITIVITY = "sensitivity"


class FeatureStatus(StrEnum):
    OBSERVED = "OBSERVED"
    MISSING = "MISSING"
    UNSUPPORTED = "UNSUPPORTED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_AVAILABLE_AT_PREDICTION = "NOT_AVAILABLE_AT_PREDICTION"


class FrozenFeatureModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)


class FeatureValue(FrozenFeatureModel):
    """One feature and its source, event-time and information-availability lineage."""

    name: str = Field(min_length=1)
    family: Literal["workload", "calibration", "freshness", "sensitivity"]
    value: Any = None
    data_type: Literal[
        "integer", "float", "boolean", "string", "integer_list", "string_list", "json", "datetime"
    ]
    unit: str | None = None
    status: Literal[
        "OBSERVED", "MISSING", "UNSUPPORTED", "NOT_APPLICABLE", "NOT_AVAILABLE_AT_PREDICTION"
    ] = "OBSERVED"
    missing_reason: str | None = None
    source_refs: tuple[str, ...] = ()
    event_timestamp: datetime | None = None
    information_available_at: datetime | None = None
    extractor_version: str = "phase6.1.0"
    schema_version: Literal["1.0.0"] = "1.0.0"

    @field_validator("event_timestamp", "information_available_at")
    @classmethod
    def timestamps_are_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("feature lineage timestamps must be timezone-aware")
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode="after")
    def value_and_status_are_consistent(self) -> "FeatureValue":
        if self.status == "OBSERVED":
            if self.value is None:
                raise ValueError("OBSERVED features require a value")
            if self.missing_reason is not None:
                raise ValueError("OBSERVED features cannot carry a missing_reason")
        else:
            if self.value is not None:
                raise ValueError("non-observed features must not carry a value")
            if not self.missing_reason:
                raise ValueError("non-observed features require an explicit missing_reason")
        if self.status == "OBSERVED":
            valid_type = {
                "integer": isinstance(self.value, int) and not isinstance(self.value, bool),
                "float": isinstance(self.value, (int, float)) and not isinstance(self.value, bool),
                "boolean": isinstance(self.value, bool),
                "string": isinstance(self.value, str),
                "integer_list": isinstance(self.value, list) and all(
                    isinstance(item, int) and not isinstance(item, bool) for item in self.value
                ),
                "string_list": isinstance(self.value, list) and all(isinstance(item, str) for item in self.value),
                "datetime": isinstance(self.value, str),
                "json": True,
            }[self.data_type]
            if not valid_type:
                raise ValueError(f"value does not match declared data_type={self.data_type!r}")
            if self.data_type == "float" and not __import__("math").isfinite(float(self.value)):
                raise ValueError("float feature values must be finite")
        try:
            json.dumps(self.value, sort_keys=True, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("feature values must be finite JSON-serializable values") from exc
        return self


class FeatureVector(FrozenFeatureModel):
    """Model-input features only; reference labels are deliberately separate contracts."""

    schema_version: Literal["1.0.0"] = "1.0.0"
    extractor_version: str = "phase6.1.0"
    workload_id: str = Field(min_length=1)
    backend_name: str = Field(min_length=1)
    prediction_time: datetime
    features: tuple[FeatureValue, ...]

    @field_validator("prediction_time")
    @classmethod
    def prediction_timestamp_is_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("prediction_time must be timezone-aware")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_feature_identity_and_availability(self) -> "FeatureVector":
        names = [feature.name for feature in self.features]
        if len(names) != len(set(names)):
            raise ValueError("feature names must be unique within a vector")
        for feature in self.features:
            if feature.information_available_at is not None and feature.information_available_at > self.prediction_time:
                raise ValueError(
                    f"feature {feature.name!r} was unavailable at prediction_time"
                )
            if feature.event_timestamp is not None and feature.event_timestamp > self.prediction_time:
                raise ValueError(f"feature {feature.name!r} has a future event timestamp")
        return self

    def to_json(self) -> str:
        """Canonical JSON representation suitable for content-addressed storage."""
        return json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )

    @classmethod
    def from_json(cls, payload: str) -> "FeatureVector":
        return cls.model_validate_json(payload)

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self.to_json().encode("utf-8")).hexdigest()

    def family_values(self, family: str) -> dict[str, Any]:
        return {
            feature.name: feature.value
            for feature in self.features
            if feature.family == family and feature.status == "OBSERVED"
        }


def observed_feature(
    name: str,
    family: str,
    value: Any,
    data_type: str,
    *,
    unit: str | None = None,
    source_refs: tuple[str, ...] = (),
    event_timestamp: datetime | None = None,
    information_available_at: datetime | None = None,
    extractor_version: str = "phase6.1.0",
) -> FeatureValue:
    return FeatureValue(
        name=name,
        family=family,
        value=value,
        data_type=data_type,
        unit=unit,
        status="OBSERVED",
        source_refs=source_refs,
        event_timestamp=event_timestamp,
        information_available_at=information_available_at,
        extractor_version=extractor_version,
    )


def unavailable_feature(
    name: str,
    family: str,
    data_type: str,
    reason: str,
    *,
    status: str = "MISSING",
    unit: str | None = None,
    source_refs: tuple[str, ...] = (),
    event_timestamp: datetime | None = None,
    information_available_at: datetime | None = None,
    extractor_version: str = "phase6.1.0",
) -> FeatureValue:
    return FeatureValue(
        name=name,
        family=family,
        value=None,
        data_type=data_type,
        unit=unit,
        status=status,
        missing_reason=reason,
        source_refs=source_refs,
        event_timestamp=event_timestamp,
        information_available_at=information_available_at,
        extractor_version=extractor_version,
    )
