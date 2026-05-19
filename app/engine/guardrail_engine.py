import asyncio
from typing import Any

from app.schemas import (
    BatchIngestResponse,
    FieldHealingResult,
    HealedReading,
    TelemetryBatch,
    TelemetryPoint,
)
from app.services.anomaly import AnomalyDetector
from app.services.confidence import CONFIDENCE_REVIEW_THRESHOLD, ConfidenceScorer
from app.services.history_store import NUMERIC_FIELDS, DeviceHistoryStore
from app.services.imputation import DataImputer
from app.services.review_queue import ReviewQueue
from plugins.base_plugin import ValidationPlugin


class GuardrailEngine:
    """Core pipeline: validate → detect anomalies → impute → score → route."""

    def __init__(
        self,
        plugins: list[ValidationPlugin],
        history: DeviceHistoryStore,
        review_queue: ReviewQueue,
    ) -> None:
        self._plugins = plugins
        self._history = history
        self._review_queue = review_queue
        self._anomaly = AnomalyDetector(history)
        self._imputer = DataImputer(history)
        self._confidence = ConfidenceScorer()

    async def process_batch(self, batch: TelemetryBatch) -> BatchIngestResponse:
        tasks = [asyncio.to_thread(self._process_reading, point) for point in batch.readings]
        healed_readings = await asyncio.gather(*tasks)

        all_field_results: list[FieldHealingResult] = []
        validation_failures = 0
        for reading in healed_readings:
            all_field_results.extend(reading.field_results)
            if not reading.validation_passed:
                validation_failures += 1

        batch_confidence = self._confidence.score_batch(
            all_field_results,
            validation_passed=validation_failures == 0,
            validation_message_count=sum(len(r.validation_messages) for r in healed_readings),
        )
        review_required = batch_confidence < CONFIDENCE_REVIEW_THRESHOLD

        response = BatchIngestResponse(
            confidence_score=batch_confidence,
            review_required=review_required,
            readings=healed_readings,
            routed_to_review_queue=False,
        )

        if review_required:
            await asyncio.to_thread(
                self._review_queue.enqueue,
                response.batch_id,
                batch_confidence,
                response.model_dump(mode="json"),
            )
            response.routed_to_review_queue = True

        return response

    def _process_reading(self, point: TelemetryPoint) -> HealedReading:
        payload = point.model_dump()
        validation_messages: list[str] = []
        validation_passed = True

        for plugin in self._plugins:
            result = plugin.validate(payload)
            if not result.passed:
                validation_passed = False
                if result.message:
                    validation_messages.append(f"{plugin.name}: {result.message}")

        field_results: list[FieldHealingResult] = []
        healed_values: dict[str, float] = {}

        for field in NUMERIC_FIELDS:
            if field not in point.model_fields_set and getattr(point, field) is None:
                continue
            raw = getattr(point, field)
            result = self._heal_field(point.device_id, point.timestamp, field, raw)
            field_results.append(result)
            healed_values[field] = result.healed
            if not result.imputed and not result.anomaly_detected:
                self._history.append(point.device_id, field, point.timestamp, result.healed)

        return HealedReading(
            device_id=point.device_id,
            timestamp=point.timestamp,
            healed_values=healed_values,
            field_results=field_results,
            validation_passed=validation_passed,
            validation_messages=validation_messages,
        )

    def _heal_field(
        self,
        device_id: str,
        timestamp: Any,
        field: str,
        raw: float | None,
    ) -> FieldHealingResult:
        if raw is None:
            healed, method = self._imputer.impute(device_id, field, timestamp)
            return FieldHealingResult(
                field=field,
                original=None,
                healed=healed,
                imputed=True,
                anomaly_detected=False,
                method=method,
            )

        is_anomaly, _severity = self._anomaly.is_anomaly(device_id, field, raw)
        if is_anomaly:
            healed, method = self._imputer.impute(device_id, field, timestamp, force=True)
            return FieldHealingResult(
                field=field,
                original=raw,
                healed=healed,
                imputed=True,
                anomaly_detected=True,
                method=method,
            )

        return FieldHealingResult(
            field=field,
            original=raw,
            healed=raw,
            imputed=False,
            anomaly_detected=False,
            method="none",
        )
