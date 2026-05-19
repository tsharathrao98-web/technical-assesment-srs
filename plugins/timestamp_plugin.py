from datetime import datetime, timedelta, timezone

from plugins.base_plugin import ValidationPlugin, ValidationResult

MAX_FUTURE_SKEW = timedelta(minutes=5)
MAX_PAST_AGE = timedelta(days=30)


class TimestampValidationPlugin(ValidationPlugin):
    name = "timestamp"

    def validate(self, payload: dict) -> ValidationResult:
        ts = payload.get("timestamp")
        if not isinstance(ts, datetime):
            return ValidationResult(passed=False, message="timestamp must be a datetime")

        now = datetime.now(timezone.utc)
        ts_aware = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
        if ts_aware > now + MAX_FUTURE_SKEW:
            return ValidationResult(passed=False, message="timestamp too far in the future")
        if ts_aware < now - MAX_PAST_AGE:
            return ValidationResult(passed=False, message="timestamp too old")
        return ValidationResult(passed=True)
