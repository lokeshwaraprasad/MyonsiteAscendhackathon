import json
from typing import Any


def canonical_json(data: Any) -> str:
    """Produce deterministic JSON string for hashing."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def canonical_loads(data: Any) -> Any:
    if isinstance(data, str):
        return json.loads(data)
    return data
