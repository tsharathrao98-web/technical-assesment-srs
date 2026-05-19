# Problem Statement 1 - Self Healing AI Ingestion Pipeline

Guardrail service for high-frequency IoT telemetry: validates incoming JSON, detects anomalies, imputes bad or missing values, scores batch confidence, and routes low-confidence batches to a review queue.

## Features

- **Async FastAPI** batch ingestion (`POST /ingest`) with parallel per-reading processing
- **Strict Pydantic v2** schemas (`TelemetryBatch`, `TelemetryPoint`)
- **Plugin architecture** — add validation rules without changing the core engine (see `plugins/`)
- **Anomaly detection** — Z-score + Isolation Forest on per-device history
- **Data imputation** — linear regression + EMA blend on time series; mean fallback
- **Batch confidence score** — routes to SQLite review queue when score &lt; 0.7

## Project layout

```
app/
  main.py              # FastAPI routes
  schemas.py           # Pydantic models
  engine/              # GuardrailEngine orchestrator
  services/            # anomaly, imputation, confidence, review queue, history
plugins/
  base_plugin.py       # ValidationPlugin ABC
  range_plugin.py      # example plugin
  timestamp_plugin.py  # example plugin
data/
  review_queue.db      # created at runtime
```

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API

### `POST /ingest` — batch ingestion

```json
{
  "readings": [
    {
      "device_id": "sensor_001",
      "timestamp": "2026-05-19T10:00:00",
      "temperature": 21.5,
      "pressure": 101.3
    }
  ]
}
```

Response includes `confidence_score`, `review_required`, per-field `field_results`, and `healed_values`.

### `POST /ingest/single` — single reading (wrapped as batch of one)

### `GET /review-queue` — list low-confidence batches

### `GET /health`

## Adding a plugin

```python
from plugins.base_plugin import ValidationPlugin, ValidationResult

class MyPlugin(ValidationPlugin):
    name = "my_rule"

    def validate(self, payload: dict) -> ValidationResult:
        ...
```

Register it in `plugins/__init__.py` → `default_plugins()`.

## Tests

```bash
pytest tests/ -v
```