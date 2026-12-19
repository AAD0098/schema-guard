import unittest

from validation import FieldRule, error_response, validate_batch, validate_payload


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


class TestBatchValidation(unittest.TestCase):
    def test_empty_batch(self):
        self.assertEqual(validate_batch([], USER_SCHEMA), ([], {}))

    def test_valid_items_are_sanitized_in_order(self):
        rows = [{"name": "  Zoe ", "age": 24}, {"name": " Ada ", "age": 30}]
        valid, errors = validate_batch(rows, USER_SCHEMA)
        self.assertEqual(valid, [{"name": "Zoe", "age": 24}, {"name": "Ada", "age": 30}])
        self.assertEqual(errors, {})

    def test_errors_keep_original_indices_and_later_rows_are_checked(self):
        rows = [None, {"name": " Ada ", "age": 30}, {"age": -1}, {"name": "Zoe", "age": 24}]
        valid, errors = validate_batch(rows, USER_SCHEMA)
        self.assertEqual(valid, [{"name": "Ada", "age": 30}, {"name": "Zoe", "age": 24}])
        self.assertEqual(errors, {i: validate_payload(rows[i], USER_SCHEMA)[1] for i in (0, 2)})

    def test_extra_fields_follow_single_payload_policy(self):
        row = {"name": "Ada", "age": 30, "extra": True}
        self.assertIn(0, validate_batch([row], USER_SCHEMA)[1])
        self.assertEqual(
            validate_batch([row], USER_SCHEMA, allow_extra=True),
            ([{"name": "Ada", "age": 30}], {}),
        )


if __name__ == "__main__":
    unittest.main()
