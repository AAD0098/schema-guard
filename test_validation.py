import unittest

from validation import FieldRule, error_response, validate_payload


USER_SCHEMA = {
    "name": FieldRule(str, required=True, min_length=2, max_length=50),
    "age": FieldRule(int, required=True, min_value=0, max_value=150),
    "nickname": FieldRule(str, required=False, max_length=30),
}


class TestValidation(unittest.TestCase):
    def test_valid_payload_is_sanitized(self):
        ok, data = validate_payload({"name": "  Ada  ", "age": 30}, USER_SCHEMA)
        self.assertTrue(ok)
        self.assertEqual(data, {"name": "Ada", "age": 30})

    def test_missing_required_field(self):
        ok, body = validate_payload({"age": 30}, USER_SCHEMA)
        self.assertFalse(ok)
        self.assertEqual(body["error"]["code"], "validation_error")
        self.assertIn({"field": "name", "issue": "missing_required_field"}, body["error"]["details"])

    def test_wrong_type_including_bool_for_int(self):
        ok, body = validate_payload({"name": "Ada", "age": True}, USER_SCHEMA)
        self.assertFalse(ok)
        self.assertIn({"field": "age", "issue": "invalid_type"}, body["error"]["details"])

    def test_non_dict_payload(self):
        ok, body = validate_payload(["bad"], USER_SCHEMA)
        self.assertFalse(ok)
        self.assertEqual(body["error"]["code"], "invalid_payload")

    def test_error_response_shape(self):
        status, body = error_response("bad_request", "Invalid input", [{"field": "x", "issue": "bad"}])
        self.assertEqual(status, 400)
        self.assertEqual(set(body["error"].keys()), {"code", "message", "details"})


if __name__ == "__main__":
    unittest.main()
