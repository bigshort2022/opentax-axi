import copy
import unittest

from opentax_axi.contracts import (
    GuardError,
    candidate_fields,
    canonical,
    equal,
    parse_json,
    validate_plan,
)

STATE = {
    "meta": {"returnId": "11111111-1111-4111-8111-111111111111", "year": 2025},
    "inputs": {
        "sample": [
            {"id": "sample_01", "fields": {"amount": 10, "source": "retained", "nested": {"x": 2}}}
        ]
    },
}


class ContractTests(unittest.TestCase):
    def test_full_fields_preserved(self):
        original = STATE["inputs"]["sample"][0]["fields"]
        result = candidate_fields(original, {"amount": 11})
        self.assertEqual(result, {"amount": 11, "source": "retained", "nested": {"x": 2}})
        result["nested"]["x"] = 9
        self.assertEqual(original["nested"]["x"], 2)

    def test_nested_patch_preserves_sibling_facts(self):
        original = {"address": {"city": "before", "source": "retained"}, "amount": 10}
        self.assertEqual(
            candidate_fields(original, {"address": {"city": "after"}}),
            {"address": {"city": "after", "source": "retained"}, "amount": 10},
        )

    def test_container_erasure_and_shape_changes_are_refused(self):
        for original, patch in [
            ({"entries": [{"source": "keep"}]}, {"entries": []}),
            ({"address": {"city": "keep"}}, {"address": "erased"}),
            ({"amount": 10}, {"amount": {"wrapper": 11}}),
        ]:
            with self.subTest(patch=patch), self.assertRaises(GuardError):
                candidate_fields(original, patch)
        value = {"entries": [{"source": "keep"}]}
        self.assertEqual(candidate_fields(value, copy.deepcopy(value)), value)

    def test_partial_payload_is_not_a_candidate(self):
        self.assertNotEqual(
            candidate_fields({"amount": 10, "source": "keep"}, {"amount": 11}), {"amount": 11}
        )

    def test_invalid_patches(self):
        for patch in (
            {},
            [],
            {"absent": 1},
            {"amount": None},
            {"fields": {"amount": 2}},
            {"amount": float("nan")},
            {"amount": float("inf")},
        ):
            with self.subTest(patch=patch), self.assertRaises(GuardError):
                candidate_fields({"amount": 10, "source": "keep"}, patch)

    def test_duplicate_keys_and_nonfinite_json_rejected(self):
        for text in (
            '{"x":1,"x":2}',
            '{"x":NaN}',
            '{"x":Infinity}',
            '{"x":-Infinity}',
            '{"x":1e309}',
        ):
            with self.subTest(text=text), self.assertRaises(GuardError):
                parse_json(text)

    def test_scalar_type_changes_are_refused(self):
        original = {"amount": 10, "flag": True, "name": "kept", "nested": {"x": 2}, "empty": None}
        for patch, code in [
            ({"amount": "banana"}, "SCALAR_TYPE_CHANGE"),
            ({"amount": True}, "SCALAR_TYPE_CHANGE"),
            ({"flag": 1}, "SCALAR_TYPE_CHANGE"),
            ({"name": 5}, "SCALAR_TYPE_CHANGE"),
            ({"nested": {"x": "two"}}, "SCALAR_TYPE_CHANGE"),
            ({"empty": 5}, "NULL_FIELD_TYPE_UNVERIFIED"),
        ]:
            with self.subTest(patch=patch):
                with self.assertRaises(GuardError) as ctx:
                    candidate_fields(original, patch)
                self.assertEqual(ctx.exception.code, code)
        self.assertEqual(candidate_fields(original, {"amount": 10.5})["amount"], 10.5)

    def test_numbers_compare_by_value_not_spelling(self):
        value = parse_json('{"x":50000.0,"y":5e4,"z":-0.0,"half":0.5}')
        self.assertEqual(value, {"x": 50000, "y": 50000, "z": 0, "half": 0.5})
        self.assertTrue(equal(value["x"], parse_json("50000")))
        self.assertEqual(canonical(value), '{"half":0.5,"x":50000,"y":50000,"z":0}')

    def test_canonical_distinguishes_bool_and_number(self):
        self.assertNotEqual(canonical({"x": True}), canonical({"x": 1}))

    def plan(self):
        from opentax_axi.contracts import forms_from_state, sha256

        raw = canonical(STATE)
        return {
            "format": "opentax-guard/1",
            "plan_id": "c" * 32,
            "workspace": "/private/work",
            "binary": "/private/tool",
            "binary_sha256": "a" * 64,
            "version": "2.0.14",
            "return_id": STATE["meta"]["returnId"],
            "entry_id": "sample_01",
            "before_raw": raw,
            "before_sha256": sha256(raw.encode()),
            "forms_before": forms_from_state(STATE),
            "node_type": "sample",
            "patch": {"amount": 11},
            "candidate": {"amount": 11, "source": "retained", "nested": {"x": 2}},
        }

    def test_valid_plan_reconstructed_not_trusted(self):
        p = self.plan()
        before, expected, original = validate_plan(p)
        self.assertEqual(before, STATE)
        self.assertEqual(expected["inputs"]["sample"][0]["fields"]["amount"], 11)
        self.assertEqual(original["source"], "retained")

    def test_tampered_plan_fails(self):
        mutations = [
            ("candidate", {"amount": 11}),
            ("before_sha256", "b" * 64),
            ("return_id", "22222222-2222-4222-8222-222222222222"),
            ("entry_id", "../escape"),
            ("node_type", "other"),
            ("forms_before", []),
            ("version", "2.0.99"),
        ]
        for field, value in mutations:
            p = self.plan()
            p[field] = value
            with self.subTest(field=field), self.assertRaises(GuardError):
                validate_plan(p)

    def test_wrong_baseline_root_is_bounded_error(self):
        from opentax_axi.contracts import sha256

        for raw in ("null", "[]", "1", '"text"'):
            p = self.plan()
            p["before_raw"] = raw
            p["before_sha256"] = sha256(raw.encode())
            with self.subTest(raw=raw), self.assertRaises(GuardError):
                validate_plan(p)

    def test_extra_plan_fields_rejected(self):
        p = self.plan()
        p["hidden"] = True
        with self.assertRaises(GuardError):
            validate_plan(p)

    def test_duplicate_entry_ids_rejected(self):
        from opentax_axi.contracts import forms_from_state

        state = copy.deepcopy(STATE)
        state["inputs"]["other"] = copy.deepcopy(state["inputs"]["sample"])
        with self.assertRaises(GuardError):
            forms_from_state(state)


if __name__ == "__main__":
    unittest.main()
