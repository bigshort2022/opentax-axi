import unittest

from opentax_axi.contracts import PublicCodeError
from opentax_axi.synthetic import BASIS, corrected_entries, generate


def by_id(dataset):
    return {household["id"]: household for household in dataset["households"]}


def fields(household, key):
    return next(e["fields"] for e in household["entries"] if e["key"] == key)


class GeneratorTests(unittest.TestCase):
    def test_same_request_reproduces_the_dataset(self):
        self.assertEqual(generate(7, 3), generate(7, 3))

    def test_seed_moves_later_variants_but_never_the_calibrated_profile(self):
        first, second = by_id(generate(1, 3)), by_id(generate(2, 3))
        for archetype in ("wage-earner", "small-business-owner"):
            self.assertEqual(first[archetype + "-000"], second[archetype + "-000"])
            self.assertNotEqual(first[archetype + "-001"], second[archetype + "-001"])

    def test_calibrated_profile_carries_the_published_basis_amounts(self):
        households = by_id(generate())
        wages, receipts, expenses = (item["value"] for item in BASIS)
        self.assertEqual(fields(households["wage-earner-000"], "w2")["box1_wages"], wages)
        business = fields(households["small-business-owner-000"], "business")
        self.assertEqual(business["line_1_gross_receipts"], receipts)
        self.assertEqual(
            sum(v for k, v in business.items() if k[:5] == "line_" and k[5].isdigit()) - receipts,
            expenses,
        )

    def test_every_wage_statement_and_its_correction_is_internally_consistent(self):
        for household in generate(3, 6)["households"]:
            if household["archetype"] != "wage-earner":
                continue
            original = fields(household, "w2")
            corrected = fields({"entries": corrected_entries(household)}, "w2")
            self.assertEqual(corrected["box1_wages"], original["box1_wages"] + 500)
            for statement in (original, corrected):
                wages = statement["box1_wages"]
                self.assertEqual(statement["box3_ss_wages"], wages)
                self.assertEqual(statement["box5_medicare_wages"], wages)
                self.assertEqual(statement["box4_ss_withheld"], round(wages * 0.062, 2))
                self.assertEqual(statement["box6_medicare_withheld"], round(wages * 0.0145, 2))

    def test_correction_changes_only_its_own_entry(self):
        for household in generate(3, 2)["households"]:
            target = household["correction"]["entry"]
            for before, after in zip(household["entries"], corrected_entries(household)):
                if before["key"] == target:
                    self.assertNotEqual(before["fields"], after["fields"])
                    self.assertEqual(before["fields"].keys(), after["fields"].keys())
                else:
                    self.assertEqual(before, after)

    def test_identifiers_are_unique_and_in_never_issued_ranges(self):
        households = generate(5, 50)["households"]
        people = [fields(h, "general")["taxpayer_ssn"] for h in households]
        self.assertEqual(len(set(people)), len(households))
        self.assertTrue(all(ssn.startswith("000-00-") and len(ssn) == 11 for ssn in people))
        employers = [
            fields(h, "w2")["employer_ein"] for h in households if h["archetype"] == "wage-earner"
        ]
        self.assertEqual(len(set(employers)), len(employers))
        self.assertTrue(all(ein.startswith("00-") for ein in employers))

    def test_out_of_range_requests_are_refused(self):
        for seed, count in ((0, 0), (0, 51), (0, True), (-1, 1), ("0", 1), (2**32, 1)):
            with self.subTest(seed=seed, count=count):
                with self.assertRaises(PublicCodeError) as ctx:
                    generate(seed, count)
                self.assertEqual(ctx.exception.code, "synthetic_invalid_request")


if __name__ == "__main__":
    unittest.main()
