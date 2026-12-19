"""Schema-based input validation and structured error response helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FieldRule:
    """Validation rule for a single payload field."""

    expected_type: type | tuple[type, ...]
    required: bool = True
    min_length: int | None = None
    max_length: int | None = None
    min_value: int | float | None = None
    max_value: int | float | None = None


def error_response(code: str, message: str, details: list[dict[str, str]] | None = None, status: int = 400) -> tuple[int, dict[str, Any]]:
    """Return a consistent, machine-readable error response tuple (status, body)."""
    return status, {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
        }
    }


def validate_payload(
    payload: Any,
    schema: dict[str, FieldRule],
    *,
    allow_extra: bool = False,
) -> tuple[bool, dict[str, Any]]:
    """Validate a mapping payload against field rules.

    Returns (True, sanitized_payload) on success, or (False, error_body) on failure.
    """
    if not isinstance(payload, dict):
        _, body = error_response("invalid_payload", "Request payload must be a JSON object.")
        return False, body

    details: list[dict[str, str]] = []
    sanitized: dict[str, Any] = {}

    for field, rule in schema.items():
        if field not in payload or payload[field] is None:
            if rule.required:
                details.append({"field": field, "issue": "missing_required_field"})
            continue

        value = payload[field]
        # bool is a subclass of int in Python; reject booleans where int/float is expected.
        if isinstance(value, bool) and (rule.expected_type is int or rule.expected_type is float or (isinstance(rule.expected_type, tuple) and (int in rule.expected_type or float in rule.expected_type) and bool not in rule.expected_type)):
            details.append({"field": field, "issue": "invalid_type"})
            continue

        if not isinstance(value, rule.expected_type):
            details.append({"field": field, "issue": "invalid_type"})
            continue

        if isinstance(value, str):
            value = value.strip()
            if rule.min_length is not None and len(value) < rule.min_length:
                details.append({"field": field, "issue": f"min_length_{rule.min_length}"})
                continue
            if rule.max_length is not None and len(value) > rule.max_length:
                details.append({"field": field, "issue": f"max_length_{rule.max_length}"})
                continue

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if rule.min_value is not None and value < rule.min_value:
                details.append({"field": field, "issue": f"min_value_{rule.min_value}"})
                continue
            if rule.max_value is not None and value > rule.max_value:
                details.append({"field": field, "issue": f"max_value_{rule.max_value}"})
                continue

        sanitized[field] = value

    if not allow_extra:
        for extra in sorted(set(payload.keys()) - set(schema.keys())):
            details.append({"field": str(extra), "issue": "unexpected_field"})

    if details:
        _, body = error_response("validation_error", "One or more fields failed validation.", details)
        return False, body

    return True, sanitized
