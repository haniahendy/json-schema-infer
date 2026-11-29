"""Schema inference by merging observations across documents."""

from __future__ import annotations

from typing import Any, Dict, List

ENUM_MAX_DISTINCT = 8
ENUM_MIN_STRING_LEN_RATIO = 0.0  # placeholder for future heuristics


def _type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    raise TypeError(f"unsupported value type: {type(value).__name__}")


def _merge_types(types: List[str]) -> List[str]:
    """Unify a set of observed types. integer + number -> number."""
    seen = set(types)
    if "number" in seen:
        seen.discard("integer")
    order = ["null", "boolean", "integer", "number", "string",
             "array", "object"]
    return [t for t in order if t in seen]


class _Node:
    """Accumulator for one JSON path across documents."""

    def __init__(self) -> None:
        self.types: List[str] = []
        self.seen = 0
        self.children: Dict[str, "_Node"] = {}
        self.items: "_Node" = None
        self.enum_values: set = set()
        self.enum_overflow = False
        self.num_min = None
        self.num_max = None

    def observe(self, value: Any) -> None:
        t = _type_name(value)
        if t not in self.types:
            self.types.append(t)
        self.seen += 1
        if t in ("integer", "number"):
            x = float(value)
            self.num_min = x if self.num_min is None else min(self.num_min, x)
            self.num_max = x if self.num_max is None else max(self.num_max, x)
        elif t == "string":
            if not self.enum_overflow:
                self.enum_values.add(value)
                if len(self.enum_values) > ENUM_MAX_DISTINCT:
                    self.enum_overflow = True
                    self.enum_values = set()
        elif t == "array":
            if self.items is None:
                self.items = _Node()
            for item in value:
                self.items.observe(item)
        elif t == "object":
            for key, sub in value.items():
                self.children.setdefault(key, _Node()).observe(sub)

    def to_schema(self, total_docs: int) -> Dict[str, Any]:
        schema: Dict[str, Any] = {}
        merged = _merge_types(self.types)
        schema["type"] = merged[0] if len(merged) == 1 else merged
        if self.enum_values and "string" in merged:
            schema["enum"] = sorted(self.enum_values)
        if self.num_min is not None:
            schema["minimum"] = self.num_min
            schema["maximum"] = self.num_max
        if self.items is not None:
            schema["items"] = self.items.to_schema(total_docs)
        if self.children:
            schema["properties"] = {
                key: child.to_schema(total_docs)
                for key, child in sorted(self.children.items())
            }
            schema["required"] = sorted(
                key for key, child in self.children.items()
                if child.seen >= self.seen)
        return schema


def infer_schema(documents: List[Any]) -> Dict[str, Any]:
    """Infer a schema describing all given documents."""
    if not documents:
        raise ValueError("need at least one document to infer from")
    root = _Node()
    for doc in documents:
        root.observe(doc)
    return root.to_schema(len(documents))
