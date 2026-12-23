import unittest

from validation import FieldRule, validate_batch, validate_payload


class KeyLimitTests(unittest.TestCase):
    def test_inclusive_limit_and_default(self):
        data = {"name": " A ", "age": 12}
        schema = {"name": FieldRule(str), "age": FieldRule(int)}
        for limit in (None, 2):
            self.assertEqual(validate_payload(data, schema, max_keys=limit),
                             (True, {"name": "A", "age": 12}))
        self.assertEqual(validate_payload({}, {}, max_keys=0), (True, {}))

    def test_rejects_before_field_or_extra_key_iteration(self):
        class Untouched(dict):
            def items(self):
                raise AssertionError("schema was traversed")

            def keys(self):
                raise AssertionError("extra keys were collected")

        for allow in (True, False):
            ok, body = validate_payload(Untouched(x=None), Untouched(), max_keys=0,
                                        allow_extra=allow)
            self.assertFalse(ok)
            self.assertEqual(body["error"]["details"],
                             [{"field": "$", "issue": "max_keys_exceeded"}])

    def test_nested_limit_per_object(self):
        schema = {"rows": FieldRule(list, items=FieldRule(dict, fields={"n": FieldRule(int)}))}
        rows = [{"n": 1}, {"n": 2}]
        self.assertTrue(validate_payload({"rows": rows}, schema, max_keys=1)[0])
        rows[1] = {"x": 1, "y": 2}
        ok, body = validate_payload({"rows": rows}, schema, max_keys=1)
        self.assertFalse(ok)
        self.assertEqual(body["error"]["details"],
                         [{"field": "rows[1]", "issue": "max_keys_exceeded"}])

    def test_batch_keeps_indices_and_skips_oversized_field_validator(self):
        seen = []
        schema = {"data": FieldRule(dict, validator=seen.append)}
        good, errors = validate_batch([{"data": {"a": 1, "b": 2}}, {"data": {}}],
                                      schema, max_keys=1)
        self.assertEqual(good, [{"data": {}}])
        self.assertEqual(seen, [{}])
        self.assertEqual(errors[0]["error"]["details"],
                         [{"field": "data", "issue": "max_keys_exceeded"}])

    def test_invalid_limits_even_for_empty_batches(self):
        for limit in (-1, True, 1.5, "1"):
            for validate, data in ((validate_payload, {}), (validate_batch, [])):
                with self.subTest(limit=limit, validate=validate), self.assertRaises(ValueError):
                    validate(data, {}, max_keys=limit)
