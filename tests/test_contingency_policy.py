import unittest

from scripts.contingency_policy import classify_receipt, is_preview_run, is_contingency_attempt


class ContingencyPolicyTests(unittest.TestCase):
    def test_delivered_blocks_recovery(self):
        self.assertEqual(classify_receipt({"status": "DELIVERED"})[0], "SKIP_DELIVERED")

    def test_partial_holds_recovery(self):
        self.assertEqual(classify_receipt({"status": "PARTIAL"})[0], "PARTIAL_HOLD")

    def test_failed_without_evidence_allows_recovery(self):
        self.assertEqual(
            classify_receipt({"status": "FAILED", "delivered_assets": [], "delivery_evidence": []})[0],
            "RECOVERY_ELIGIBLE",
        )

    def test_failed_with_delivered_component_holds(self):
        self.assertEqual(
            classify_receipt({"status": "FAILED", "delivered_assets": ["Oil"]})[0],
            "PARTIAL_HOLD",
        )

    def test_failed_with_telegram_evidence_holds(self):
        self.assertEqual(
            classify_receipt({"status": "FAILED", "delivery_evidence": [{"message_id": 123}]})[0],
            "PARTIAL_HOLD",
        )

    def test_preview_run_is_identified_and_not_a_recovery_attempt(self):
        run = {"event": "workflow_dispatch", "display_title": "PREVIEW - Energy Reports"}
        self.assertTrue(is_preview_run(run))
        self.assertFalse(is_contingency_attempt(run))

    def test_regular_manual_run_is_not_a_contingency_attempt(self):
        run = {"event": "workflow_dispatch", "display_title": "Energy Reports"}
        self.assertFalse(is_preview_run(run))
        self.assertFalse(is_contingency_attempt(run))

    def test_named_contingency_run_blocks_repeat_attempt(self):
        run = {"event": "workflow_dispatch", "display_title": "CONTINGENCY - Energy Reports"}
        self.assertFalse(is_preview_run(run))
        self.assertTrue(is_contingency_attempt(run))

    def test_missing_or_invalid_receipt_is_unknown(self):
        self.assertEqual(classify_receipt(None)[0], "UNKNOWN")
        self.assertEqual(classify_receipt({})[0], "UNKNOWN")
        self.assertEqual(classify_receipt({"status": "PENDING"})[0], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
