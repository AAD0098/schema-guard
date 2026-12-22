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

## Run Tests

```bash
python -m unittest -v
```
