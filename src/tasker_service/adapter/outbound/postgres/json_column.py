import json
from typing import Any

from tasker_service.adapter.constant.limits import MAX_STORED_OUTPUT_BYTES, PREVIEW_CHARACTERS


def json_text(value: Any) -> str:
    return json.dumps(value, default=str, ensure_ascii=False)


def bounded_json(value: Any) -> str | None:
    if value is None:
        return None
    encoded = json_text(value)
    if len(encoded.encode("utf-8")) <= MAX_STORED_OUTPUT_BYTES:
        return encoded
    return json_text(
        {"truncated": True, "bytes": len(encoded), "preview": encoded[:PREVIEW_CHARACTERS]}
    )
