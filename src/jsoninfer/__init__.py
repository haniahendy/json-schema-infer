"""Infer a JSON-Schema-shaped contract from sample documents, then
validate new documents against it.

Merges types across samples (int + float -> number, missing keys ->
optional), records enums for low-cardinality strings and ranges for
numbers. The inferred schema is a description of what was seen, which
is exactly what makes drift visible later.
"""

from .infer import infer_schema
from .validate import Violation, validate

__all__ = ["Violation", "infer_schema", "validate"]

__version__ = "0.1.0"
