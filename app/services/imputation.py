from datetime import datetime

import numpy as np
from sklearn.linear_model import LinearRegression

from app.services.history_store import DeviceHistoryStore, SeriesPoint

MIN_REGRESSION_POINTS = 4


class DataImputer:
    """Time-series linear regression with mean fallback for missing or garbage values."""

    def __init__(self, history: DeviceHistoryStore) -> None:
        self._history = history

    def impute(
        self,
        device_id: str,
        field: str,
        timestamp: datetime,
        *,
        force: bool = False,
    ) -> tuple[float, str]:
        series = self._history.get_series(device_id, field)
        if not series:
            series = self._history.get_series("default", field)

        if len(series) >= MIN_REGRESSION_POINTS:
            healed, method = self._regression_predict(series, timestamp)
            return healed, method

        values = [p.value for p in series]
        if values:
            return round(float(np.mean(values)), 4), "historical_mean"

        defaults = {"temperature": 21.0, "pressure": 101.3}
        return defaults.get(field, 0.0), "static_default"

    def _regression_predict(self, series: list[SeriesPoint], timestamp: datetime) -> tuple[float, str]:
        origin = series[0].timestamp
        x = np.array([(p.timestamp - origin).total_seconds() for p in series]).reshape(-1, 1)
        y = np.array([p.value for p in series])

        model = LinearRegression()
        model.fit(x, y)

        target_x = (timestamp - origin).total_seconds()
        prediction = float(model.predict([[target_x]])[0])

        # Blend with recent EMA for stability on noisy IoT streams
        alpha = 0.3
        ema = y[-1]
        for val in y[-5:]:
            ema = alpha * val + (1 - alpha) * ema
        blended = 0.7 * prediction + 0.3 * ema
        return round(blended, 4), "linear_regression_ema"
