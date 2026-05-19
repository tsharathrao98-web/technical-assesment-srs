from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime


@dataclass
class SeriesPoint:
    timestamp: datetime
    value: float


NUMERIC_FIELDS = ("temperature", "pressure")
MAX_HISTORY = 200


class DeviceHistoryStore:
    """In-memory per-device time series for anomaly detection and imputation."""

    def __init__(self, max_points: int = MAX_HISTORY) -> None:
        self._max_points = max_points
        self._series: dict[str, dict[str, deque[SeriesPoint]]] = defaultdict(
            lambda: {name: deque(maxlen=max_points) for name in NUMERIC_FIELDS}
        )

    def get_values(self, device_id: str, field: str) -> list[float]:
        return [p.value for p in self._series[device_id][field]]

    def get_series(self, device_id: str, field: str) -> list[SeriesPoint]:
        return list(self._series[device_id][field])

    def append(self, device_id: str, field: str, timestamp: datetime, value: float) -> None:
        self._series[device_id][field].append(SeriesPoint(timestamp=timestamp, value=value))

    def seed_defaults(self) -> None:
        """Bootstrap demo history so anomaly detection works on first requests."""
        base = datetime(2026, 5, 19, 10, 0, 0)
        for i, temp in enumerate([20, 21, 22, 23, 21, 22, 20, 21]):
            self.append("default", "temperature", base.replace(minute=i), float(temp))
            self.append("default", "pressure", base.replace(minute=i), 101.0 + (i % 3) * 0.1)


history_store = DeviceHistoryStore()
history_store.seed_defaults()
