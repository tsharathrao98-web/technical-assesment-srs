import numpy as np
from sklearn.ensemble import IsolationForest

from app.services.history_store import DeviceHistoryStore

Z_SCORE_THRESHOLD = 3.0
MIN_SAMPLES_FOR_MODEL = 8


class AnomalyDetector:
    """Combines Z-score and Isolation Forest for robust outlier detection."""

    def __init__(self, history: DeviceHistoryStore) -> None:
        self._history = history
        self._models: dict[tuple[str, str], IsolationForest] = {}

    def _get_model(self, device_id: str, field: str, values: list[float]) -> IsolationForest | None:
        if len(values) < MIN_SAMPLES_FOR_MODEL:
            return None
        key = (device_id, field)
        if key not in self._models:
            model = IsolationForest(contamination=0.1, random_state=42)
            model.fit(np.array(values).reshape(-1, 1))
            self._models[key] = model
        return self._models[key]

    def is_anomaly(self, device_id: str, field: str, value: float) -> tuple[bool, float]:
        """
        Returns (is_anomaly, severity) where severity is in [0, 1].
        Uses Z-score when history is thin; blends with Isolation Forest when enough data exists.
        """
        values = self._history.get_values(device_id, field)
        if not values:
            fallback = self._history.get_values("default", field)
            values = fallback if fallback else [value]

        mean = float(np.mean(values))
        std = float(np.std(values))
        z_score = abs((value - mean) / std) if std > 1e-6 else 0.0
        z_anomaly = z_score > Z_SCORE_THRESHOLD
        z_severity = min(1.0, z_score / (Z_SCORE_THRESHOLD * 2))

        model = self._get_model(device_id, field, values)
        if model is None:
            return z_anomaly, z_severity

        prediction = model.predict([[value]])[0]
        iforest_anomaly = prediction == -1
        score = model.decision_function([[value]])[0]
        iforest_severity = float(1.0 / (1.0 + np.exp(score * 2)))

        is_anomaly = z_anomaly or iforest_anomaly
        severity = max(z_severity, iforest_severity) if is_anomaly else min(z_severity, iforest_severity) * 0.3
        return is_anomaly, severity
