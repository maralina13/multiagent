from __future__ import annotations

import json
import re
from typing import Any


def extract_json(text: str) -> Any:
    """Extract JSON from plain text or markdown fenced block."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    first_object = cleaned.find("{")
    last_object = cleaned.rfind("}")
    first_array = cleaned.find("[")
    last_array = cleaned.rfind("]")

    candidates: list[tuple[int, str]] = []
    if first_object != -1 and last_object != -1 and last_object > first_object:
        candidates.append((first_object, cleaned[first_object : last_object + 1]))
    if first_array != -1 and last_array != -1 and last_array > first_array:
        candidates.append((first_array, cleaned[first_array : last_array + 1]))

    for _, candidate in sorted(candidates, key=lambda item: item[0]):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue

    repaired = _repair_truncated_json(cleaned)
    if repaired is not None:
        return repaired

    raise ValueError("LLM response does not contain valid JSON.")


def _repair_truncated_json(text: str) -> Any | None:
    """Recover useful data when a local model is cut off after valid array items."""
    start = text.find("[")
    if start == -1:
        return None

    prefix = text[start:]
    objects: list[Any] = []
    depth = 0
    object_start: int | None = None
    in_string = False
    escape = False

    for index, char in enumerate(prefix):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "{":
            if depth == 0:
                object_start = index
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0 and object_start is not None:
                candidate = prefix[object_start : index + 1]
                try:
                    objects.append(json.loads(candidate))
                except json.JSONDecodeError:
                    pass
                object_start = None

    return objects if objects else None
