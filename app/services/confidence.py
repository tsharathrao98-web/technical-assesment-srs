from app.schemas import FieldHealingResult

CONFIDENCE_REVIEW_THRESHOLD = 0.7


class ConfidenceScorer:
    """Aggregates per-field signals into a single batch confidence score."""

    def score_batch(
        self,
        field_results: list[FieldHealingResult],
        validation_passed: bool,
        validation_message_count: int,
    ) -> float:
        if not field_results:
            return 0.5 if validation_passed else 0.3

        field_scores = [self._field_score(r) for r in field_results]
        avg_field = sum(field_scores) / len(field_scores)

        validation_penalty = 0.0
        if not validation_passed:
            validation_penalty = 0.15 + min(0.2, validation_message_count * 0.05)

        score = max(0.0, min(1.0, avg_field - validation_penalty))
        return round(score, 4)

    def _field_score(self, result: FieldHealingResult) -> float:
        if result.imputed:
            return 0.55
        if result.anomaly_detected:
            return 0.62
        return 0.95
