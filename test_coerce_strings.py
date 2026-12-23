import unittest
from urllib.parse import parse_qs

from validation import FieldRule, coerce_strings, validate_payload


class QueryTests(unittest.TestCase):
    def test_conversion_is_explicit(self):
        schema = dict(page=FieldRule(int), rate=FieldRule(float), active=FieldRule(bool))
        params = dict(page=" 02 ", rate="-1.25e2", active=" FALSE ")
        self.assertFalse(validate_payload(params, schema)[0])
        values = coerce_strings(params, schema)
        self.assertEqual(validate_payload(values, schema),
                         (True, dict(page=2, rate=-125.0, active=False)))
        self.assertIs(values["active"], False)
        self.assertEqual(params, dict(page=" 02 ", rate="-1.25e2", active=" FALSE "))

    def test_invalid_inputs_keep_structured_errors(self):
        schema = dict(count=FieldRule(int, min_value=1), active=FieldRule(bool),
                      missing=FieldRule(float))
        params = dict(count="0", active="maybe", extra="42")
        ok, body = validate_payload(coerce_strings(params, schema), schema)
        self.assertFalse(ok)
        self.assertEqual(body["error"]["details"], [
            {"field": "count", "issue": "min_value_1"},
            {"field": "active", "issue": "invalid_type"},
            {"field": "missing", "issue": "missing_required_field"},
            {"field": "extra", "issue": "unexpected_field"},
        ])

    def test_invalid_numbers_are_preserved(self):
        for raw in ("", "nan", "INF", "1e9999", "1_000", "  invalid "):
            with self.subTest(raw=raw):
                schema = {"x": FieldRule((int, float))}
                self.assertEqual(coerce_strings({"x": raw}, schema), {"x": raw})
        self.assertEqual(coerce_strings({"x": "1.2"}, {"x": FieldRule(int)}), {"x": "1.2"})

    def test_repeated_parameters_preserve_input_and_error_index(self):
        params = parse_qs("flag=1&flag=0&flag=True&flag=bad")
        schema = {"flag": FieldRule(list, items=FieldRule(bool))}
        converted = coerce_strings(params, schema)
        self.assertEqual(converted["flag"], [True, False, True, "bad"])
        self.assertEqual(params["flag"], ["1", "0", "True", "bad"])
        ok, body = validate_payload(converted, schema)
        self.assertFalse(ok)
        self.assertEqual(body["error"]["details"], [{"field": "flag[3]", "issue": "invalid_type"}])

    def test_union_priority_and_typed_values(self):
        schema = dict(code=FieldRule((int, str)), num=FieldRule((int, float)),
                      count=FieldRule(int), note=FieldRule(str, required=False))
        params = dict(code="001", num="2.5", count=True, note=None)
        values = coerce_strings(params, schema)
        self.assertEqual(values, dict(code="001", num=2.5, count=True, note=None))
        self.assertIs(values["count"], True)
        self.assertFalse(validate_payload(values, schema)[0])
