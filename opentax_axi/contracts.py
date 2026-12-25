"""Pure, strict contracts. No filesystem or process side effects."""

import copy
import hashlib
import json
import math
import re

# Only versions with a recorded live-copy check; see docs/evaluations.
SUPPORTED_VERSIONS = ("2.0.14", "2.7.0")
MAX_JSON_BYTES = 16 * 1024 * 1024
PLAN_KEYS = {
    "format",
    "plan_id",
    "workspace",
    "binary",
    "binary_sha256",
    "version",
    "return_id",
    "entry_id",
    "before_raw",
    "before_sha256",
    "forms_before",
    "node_type",
    "patch",
    "candidate",
}


class GuardError(Exception):
    """A bounded public error code, never an upstream error or private value."""

    def __init__(self, code, *, recovery_allowed=True, plan_sha256=None):
        self.code = code
        self.plan_sha256 = plan_sha256
        self.recovery_allowed = bool(recovery_allowed) and code != "CLI_CLEANUP_UNCERTAIN"
        super().__init__(code)


class PublicCodeError(ValueError):
    """A ValueError that is only a fixed public code, unlike stdlib messages that echo input."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_json(text):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise GuardError("DUPLICATE_JSON_KEY")
            result[k] = v
        return result

    def constant(_):
        raise GuardError("NONFINITE_JSON")

    def number(text):
        result = float(text)
        if not math.isfinite(result):
            raise GuardError("NONFINITE_JSON")
        # JSON has one number type: upstream stores 50000.0 as 50000, so compare by value.
        return int(result) if result.is_integer() else result

    try:
        if len(text.encode("utf-8")) > MAX_JSON_BYTES:
            raise GuardError("INPUT_TOO_LARGE")
        return json.loads(
            text, object_pairs_hook=pairs, parse_constant=constant, parse_float=number
        )
    except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
        raise GuardError("INVALID_JSON") from exc


def canonical(value):
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=True
        )
    except (ValueError, TypeError, RecursionError) as exc:
        raise GuardError("INVALID_VALUE") from exc


def equal(a, b):
    return canonical(a) == canonical(b)


def identifier(value, return_id=False):
    pattern = (
        r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
        if return_id
        else r"[A-Za-z0-9_][A-Za-z0-9_-]{0,119}"
    )
    if not isinstance(value, str) or re.fullmatch(pattern, value) is None:
        raise GuardError("UNSAFE_IDENTIFIER")
    return value


def forms_from_state(state):
    if (
        not isinstance(state, dict)
        or not isinstance(state.get("meta"), dict)
        or not isinstance(state.get("inputs"), dict)
    ):
        raise GuardError("UNSUPPORTED_STORE")
    forms, seen = [], set()
    for node, entries in state["inputs"].items():
        identifier(node)
        if not isinstance(entries, list):
            raise GuardError("UNSUPPORTED_STORE")
        for entry in entries:
            if (
                not isinstance(entry, dict)
                or set(entry) != {"id", "fields"}
                or not isinstance(entry["fields"], dict)
            ):
                raise GuardError("UNSUPPORTED_STORE")
            eid = identifier(entry["id"])
            if eid in seen:
                raise GuardError("AMBIGUOUS_ENTRY")
            seen.add(eid)
            forms.append({"nodeType": node, "id": eid, "fields": copy.deepcopy(entry["fields"])})
    return forms


def normalized_forms(forms):
    if not isinstance(forms, list):
        raise GuardError("UNEXPECTED_FORMS_FORMAT")
    try:
        if any(
            set(f) != {"nodeType", "id", "fields"} or not isinstance(f["fields"], dict)
            for f in forms
        ):
            raise GuardError("UNEXPECTED_FORMS_FORMAT")
        ids = [f["id"] for f in forms]
        if len(set(ids)) != len(ids):
            raise GuardError("AMBIGUOUS_ENTRY")
        return sorted(forms, key=lambda f: (f["nodeType"], f["id"]))
    except (KeyError, TypeError) as exc:
        raise GuardError("UNEXPECTED_FORMS_FORMAT") from exc


def _scalar_kind(value):
    # bool first: Python's bool is an int, JSON's boolean is not a number.
    if isinstance(value, bool):
        return "boolean"
    return "number" if isinstance(value, (int, float)) else "string"


def candidate_fields(original, patch):
    if not isinstance(original, dict) or not isinstance(patch, dict) or not patch:
        raise GuardError("INVALID_PATCH")
    if any(k not in original or v is None for k, v in patch.items()):
        raise GuardError("PATCH_REMOVES_OR_ADDS_FIELD")

    # Null at any depth could silently delete nested facts; this narrow helper refuses it.
    def no_null(v):
        if v is None:
            raise GuardError("NULL_PATCH_VALUE")
        if isinstance(v, dict):
            for x in v.values():
                no_null(x)
        if isinstance(v, list):
            for x in v:
                no_null(x)

    no_null(patch)
    canonical(patch)
    result = copy.deepcopy(original)
    for key, value in patch.items():
        old = original[key]
        if isinstance(old, dict):
            if not isinstance(value, dict):
                raise GuardError("CONTAINER_SHAPE_CHANGE")
            result[key] = candidate_fields(old, value) if value else copy.deepcopy(old)
        elif isinstance(old, list) or isinstance(value, (dict, list)):
            # Generic array replacement cannot preserve row identity safely.
            if not equal(old, value):
                raise GuardError("CONTAINER_CHANGE_REQUIRES_REVIEW")
        elif old is None:
            # The stored value is the only type authority; null establishes none.
            raise GuardError("NULL_FIELD_TYPE_UNVERIFIED")
        elif _scalar_kind(old) != _scalar_kind(value):
            raise GuardError("SCALAR_TYPE_CHANGE")
        else:
            result[key] = value
    return result


def validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != PLAN_KEYS or plan["format"] != "opentax-guard/1":
        raise GuardError("INVALID_PLAN")
    if (
        not isinstance(plan["plan_id"], str)
        or re.fullmatch("[a-f0-9]{32}", plan["plan_id"]) is None
    ):
        raise GuardError("INVALID_PLAN_ID")
    if plan["version"] not in SUPPORTED_VERSIONS:
        raise GuardError("UNSUPPORTED_VERSION")
    rid, eid = identifier(plan["return_id"], True), identifier(plan["entry_id"])
    for key in ("workspace", "binary", "before_raw", "node_type"):
        if not isinstance(plan[key], str) or not plan[key]:
            raise GuardError("INVALID_PLAN")
    for key in ("before_sha256", "binary_sha256"):
        if not isinstance(plan[key], str) or re.fullmatch("[a-f0-9]{64}", plan[key]) is None:
            raise GuardError("INVALID_PLAN")
    if sha256(plan["before_raw"].encode()) != plan["before_sha256"]:
        raise GuardError("INVALID_BASELINE_HASH")
    before = parse_json(plan["before_raw"])
    forms = forms_from_state(before)
    if before["meta"].get("returnId") != rid:
        raise GuardError("WRONG_RETURN_CONTEXT")
    if not equal(normalized_forms(forms), normalized_forms(plan["forms_before"])):
        raise GuardError("INVALID_BASELINE_FORMS")
    selected = [f for f in forms if f["id"] == eid and f["nodeType"] == plan["node_type"]]
    if len(selected) != 1:
        raise GuardError("ENTRY_NOT_FOUND")
    original = selected[0]["fields"]
    candidate = candidate_fields(original, plan["patch"])
    if not equal(candidate, plan["candidate"]):
        raise GuardError("CANDIDATE_NOT_FULL_PATCH")
    expected = copy.deepcopy(before)
    target = next(e for e in expected["inputs"][plan["node_type"]] if e["id"] == eid)
    target["fields"] = candidate
    return before, expected, original
