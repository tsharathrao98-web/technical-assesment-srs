from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TelemetryPoint(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    device_id: str = Field(..., min_length=1, max_length=128)
    timestamp: datetime
    temperature: float | None = None
    pressure: float | None = None

    @field_validator("temperature", "pressure", mode="before")
    @classmethod
    def reject_nan_strings(cls, value: Any) -> Any:
        if isinstance(value, str) and value.strip().lower() in {"", "null", "none", "nan"}:
            return None
        return value


class TelemetryBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    readings: list[TelemetryPoint] = Field(..., min_length=1, max_length=500)


class FieldHealingResult(BaseModel):
    field: str
    original: float | None
    healed: float
    imputed: bool
    anomaly_detected: bool
    method: str


class HealedReading(BaseModel):
    device_id: str
    timestamp: datetime
    healed_values: dict[str, float]
    field_results: list[FieldHealingResult]
    validation_passed: bool
    validation_messages: list[str]


class BatchIngestResponse(BaseModel):
    batch_id: str = Field(default_factory=lambda: str(uuid4()))
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    review_required: bool
    readings: list[HealedReading]
    routed_to_review_queue: bool = False
