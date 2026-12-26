from typing import Any
import json, re

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

def is_valid_identifier(name: Any) -> bool:
    return isinstance(name, str) and _IDENTIFIER_RE.match(name) is not None

def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'

def serialize_value(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, str):
        return value

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, (int, float)):
        return str(value)

    return json.dumps(value, ensure_ascii=False)
