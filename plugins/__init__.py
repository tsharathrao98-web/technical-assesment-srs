from plugins.base_plugin import ValidationPlugin
from plugins.range_plugin import RangeValidationPlugin
from plugins.timestamp_plugin import TimestampValidationPlugin


def default_plugins() -> list[ValidationPlugin]:
    return [
        RangeValidationPlugin(),
        TimestampValidationPlugin(),
    ]
