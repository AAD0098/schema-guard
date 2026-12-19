import unittest
from unittest.mock import Mock, patch
from validation import FieldRule, validate_payload
from retry import with_retry


class ConstraintTests(unittest.TestCase):
    def test_rules(self):
        schema = {
            "tag": FieldRule(str, choices=("AB", "B"), pattern="[A-Z]{2}"),
            "n": FieldRule(int, choices=(1, 2), validator=lambda v: "odd" if v % 2 else None),
        }
        self.assertTrue(validate_payload({"tag": "AB", "n": 2}, schema)[0])
        for tag, n, issue in [
            ("B", 2, "pattern_mismatch"),
            ("CD", 2, "invalid_choice"),
            ("AB", 3, "invalid_choice"),
            ("AB", 1, "odd"),
        ]:
            ok, body = validate_payload({"tag": tag, "n": n}, schema)
            self.assertFalse(ok)
            self.assertEqual(body["error"]["details"][0]["issue"], issue)
        with self.assertRaises(ValueError):
            FieldRule(str, pattern="[")

    def test_deadline(self):
        now = [0]

        def sleep(delay):
            now[0] += delay

        op = Mock(side_effect=TimeoutError)
        with patch("retry.time.monotonic", lambda: now[0]), patch("retry.time.sleep", sleep), patch(
            "retry.random.uniform", return_value=0.5
        ), self.assertLogs("retry") as logs:
            with self.assertRaisesRegex(TimeoutError, "deadline"):
                with_retry(op, idempotent=True, total_timeout=0.25)
        self.assertEqual(now[0], 0.25)
        op.assert_called_once()
        self.assertIn("exhausted", logs.output[-1])
