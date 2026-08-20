"""Type inference for raw config string values, backed by pydantic coercion."""
import re
from typing import Literal

from pydantic import TypeAdapter, ValidationError

TypeName = Literal["bool", "int", "float", "duration", "str"]

_BOOL_LITERALS = {"true", "false", "yes", "no", "on", "off"}
_DURATION_RE = re.compile(r"^\d+(ms|s|m|h|d|w)$", re.IGNORECASE)

_INT_ADAPTER = TypeAdapter(int)
_FLOAT_ADAPTER = TypeAdapter(float)


def infer_type(raw: str) -> TypeName:
    value = raw.strip()
    if not value:
        return "str"
    if value.lower() in _BOOL_LITERALS:
        return "bool"
    try:
        _INT_ADAPTER.validate_python(value)
        return "int"
    except ValidationError:
        pass
    try:
        _FLOAT_ADAPTER.validate_python(value)
        return "float"
    except ValidationError:
        pass
    if _DURATION_RE.match(value):
        return "duration"
    return "str"
