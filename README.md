# ds-project-1

DS Project 1 - Public repository with tracked engineering issues.

## Input Validation

`validation.py` provides `FieldRule`, `validate_payload`, and `error_response` using the Python standard library.

### Query parameters

Call `coerce_strings` explicitly before validation for flat query parameters
and repeated parameters represented as lists with an item rule.

```python
from validation import FieldRule, coerce_strings, validate_payload

schema = {"page": FieldRule(int, min_value=1), "active": FieldRule(bool)}
params = {"page": "2", "active": "false"}
ok, data = validate_payload(coerce_strings(params, schema), schema)
# True, {"page": 2, "active": False}
```

The helper returns a new dictionary. It trims surrounding whitespace for
conversion, accepts decimal integers and finite floats without underscores,
and recognizes true/false (case insensitive) and 1/0 for booleans. If a rule
accepts strings, they stay strings. Otherwise tuple types are tried in order.
Unknown keys and invalid values remain available for normal validation errors.
Nested objects are left untouched.

### Object size

Pass `max_keys=100` to `validate_payload` or `validate_batch` to reject
each validated object with more than 100 keys before examining its fields.
Keys count even with `allow_extra=True`. Nested objects and typed list
items have their own limits. The error detail uses `max_keys_exceeded`
with `$` for the root or the usual field path for nested objects.

The default is `None` (unlimited). Zero allows only empty objects.
Negative values and non-integers raise `ValueError`. The check runs on
parsed objects and does not limit incoming JSON bytes or visit ignored values.

## Run Tests

```bash
python -m unittest -v
```
