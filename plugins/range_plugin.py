from plugins.base_plugin import ValidationPlugin, ValidationResult

FIELD_RANGES: dict[str, tuple[float, float]] = {
    "temperature": (-50.0, 150.0),
    "pressure": (80.0, 120.0),
}


class RangeValidationPlugin(ValidationPlugin):
    name = "range"

    def validate(self, payload: dict) -> ValidationResult:
        for field, (low, high) in FIELD_RANGES.items():
            value = payload.get(field)
            if value is None:
                continue
            if not low <= value <= high:
                return ValidationResult(
                    passed=False,
                    message=f"{field}={value} outside allowed range [{low}, {high}]",
                )
        return ValidationResult(passed=True)
