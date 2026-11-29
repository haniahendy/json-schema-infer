"""Validate documents against an inferred schema."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class Violation:
    path: str
    message: str

    def __repr__(self) -> str:
        return f"{self.path}: {self.message}"


_TYPE_CHECKS = {
    "null": lambda v: v is None,
    "boolean": lambda v: isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "string": lambda v: isinstance(v, str),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
}


def _types_of(schema: Dict[str, Any]) -> List[str]:
    t = schema.get("type")
    if t is None:
        return list(_TYPE_CHECKS)
    return t if isinstance(t, list) else [t]


def validate(document: Any, schema: Dict[str, Any],
             path: str = "$") -> List[Violation]:
    """Check one document against a schema; returns every violation."""
    violations: List[Violation] = []
    allowed = _types_of(schema)
    if not any(_TYPE_CHECKS[t](document) for t in allowed):
        violations.append(Violation(
            path, f"type {type(document).__name__} not in {allowed}"))
        return violations  # deeper checks are meaningless on a type miss

    if "enum" in schema and isinstance(document, str):
        if document not in schema["enum"]:
            violations.append(Violation(
                path, f"{document!r} not in enum {schema['enum']}"))
    if isinstance(document, (int, float)) and not isinstance(document, bool):
        if "minimum" in schema and document < schema["minimum"]:
            violations.append(Violation(
                path, f"{document} below minimum {schema['minimum']}"))
        if "maximum" in schema and document > schema["maximum"]:
            violations.append(Violation(
                path, f"{document} above maximum {schema['maximum']}"))
    if isinstance(document, list) and "items" in schema:
        for i, item in enumerate(document):
            violations.extend(validate(item, schema["items"], f"{path}[{i}]"))
    if isinstance(document, dict):
        for key in schema.get("required", []):
            if key not in document:
                violations.append(Violation(path, f"missing required {key!r}"))
        for key, subschema in schema.get("properties", {}).items():
            if key in document:
                violations.extend(
                    validate(document[key], subschema, f"{path}.{key}"))
    return violations
