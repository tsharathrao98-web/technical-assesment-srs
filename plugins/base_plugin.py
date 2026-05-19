from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ValidationResult:
    passed: bool
    message: str | None = None


class ValidationPlugin(ABC):
    """Base class for guardrail validation plugins."""

    name: str = "base"

    @abstractmethod
    def validate(self, payload: dict) -> ValidationResult:
        pass
