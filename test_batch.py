import unittest

from validation import FieldRule, to_json_schema, validate_batch, validate_payload


class BatchTests(unittest.TestCase):
    schema = {"name": FieldRule(str)}

    def test_valid_and_empty(self):
        self.assertEqual(validate_batch([], self.schema), ([], {}))
        rows = [{"name": " A ", "extra": 1}, {"name": "B"}]
        self.assertEqual(validate_batch(rows, self.schema, allow_extra=True),
                         ([{"name": "A"}, {"name": "B"}], {}))

    def test_preserves_indices_after_errors(self):
        rows = [None, {"name": "A"}, {}, {"name": 1}, {"name": "B"}]
        good, errors = validate_batch(rows, self.schema)
        self.assertEqual(good, [rows[1], rows[4]])
        self.assertEqual(list(errors), [0, 2, 3])
        self.assertEqual(errors[2]["error"]["details"][0]["issue"], "missing_required_field")

    def test_nested_deprecations_are_separate(self):
        old = FieldRule(str, required=False, deprecated=True, deprecation_note="Use name")
        schema = {"user": FieldRule(dict, fields={"alias": old, **self.schema})}
        rows = [{"user": {"name": "A"}}, {"user": {"name": "B", "alias": "b"}}]
        warnings = []
        self.assertEqual(validate_batch(rows, schema, warnings=warnings), (rows, {}))
        self.assertEqual(warnings, [{"field": "user.alias", "index": 1, "issue": "deprecated",
                                     "note": "Use name"}])
        self.assertEqual(validate_payload(rows[1], schema), (True, rows[1]))
        self.assertTrue(to_json_schema({"alias": old})["properties"]["alias"]["deprecated"])
