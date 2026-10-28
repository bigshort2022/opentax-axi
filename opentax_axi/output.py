"""Shared public TOON formatting without workflow orchestration imports."""

import json
import re


def scalar(value):
    if (
        isinstance(value, str)
        and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", value)
        and value not in ("true", "false", "null")
    ):
        return value
    return json.dumps(value, ensure_ascii=True)


def emit(values):
    for key, value in values.items():
        if isinstance(value, list):
            print(f"{key}[{len(value)}]: " + ",".join(scalar(v) for v in value))
        else:
            print(f"{key}: " + scalar(value))
