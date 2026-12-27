import unittest

from opentax_axi.contracts import GuardError
from opentax_axi.reporting import public_receipt


class ReportingTests(unittest.TestCase):
    def receipt(self, status="applied_verified", verified=True, rollback=False):
        return {
            "status": status,
            "verified": verified,
            "rollback_verified": rollback,
            "plan_sha256": "a" * 64,
            "changed_fields": ["amount"],
            "employee_ssn": "PRIVATE_IDENTITY_MARKER",
            "conclusion": "PRIVATE_FINANCIAL_MARKER",
        }

    def test_only_allowlisted_verified_metadata_can_be_published(self):
        result = public_receipt(self.receipt(), "a" * 64)
        self.assertEqual(set(result), {"status", "verified", "rollback_verified", "plan_sha256"})
        self.assertNotIn("PRIVATE_", str(result))
        self.assertNotIn("amount", str(result))

    def test_private_value_cannot_be_smuggled_as_verification_flag(self):
        receipt = self.receipt()
        receipt["verified"] = "PRIVATE_IDENTITY_MARKER"
        with self.assertRaises(GuardError):
            public_receipt(receipt, "a" * 64)

    def test_inconsistent_success_and_rollback_flags_are_rejected(self):
        for status, verified, rollback in [
            ("applied_verified", False, False),
            ("failed_rolled_back", True, True),
            ("recovery_required", False, True),
            ("in_progress", True, False),
            ("accepted_unverified", True, False),
            ("accepted_unverified", False, True),
        ]:
            with self.subTest(status=status), self.assertRaises(GuardError):
                public_receipt(self.receipt(status, verified, rollback), "a" * 64)

    def test_hash_and_status_are_not_arbitrary_public_strings(self):
        for field, value in [("status", "PRIVATE_MARKER"), ("plan_sha256", "PRIVATE_MARKER")]:
            receipt = self.receipt()
            receipt[field] = value
            with self.subTest(field=field), self.assertRaises(GuardError):
                public_receipt(receipt, "a" * 64)

    def test_failed_rollback_remains_failure_in_published_metadata(self):
        result = public_receipt(self.receipt("failed_rolled_back", False, True), "a" * 64)
        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed_rolled_back")
        self.assertTrue(result["rollback_verified"])


if __name__ == "__main__":
    unittest.main()
