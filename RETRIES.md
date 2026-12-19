# Retrying transient failures

Pass a zero-argument function that starts a fresh request on each call.
Only set `idempotent=True` when repeating the operation is safe even if the
server completed the previous request before the client timed out.

```python
from urllib.request import urlopen
from retry import with_retry


def fetch_schema(url):
    def read_once():
        with urlopen(url, timeout=5) as response:
            return response.read()

    return with_retry(read_once, idempotent=True, max_attempts=3)
```

By default the operation runs once. With retries enabled, the default limit
is three total attempts. The helper retries `urllib.error.HTTPError` for
429, 502, 503 and 504, plus `TimeoutError` directly or wrapped in
`urllib.error.URLError`. Returned values pass through unchanged. The caller
receives the final exception if retries run out.

Each delay is random between zero and a ceiling that starts at half a second
and doubles up to 30 seconds. Enable INFO logging on the `retry` logger to
see the next attempt number and delay. Run `python -m unittest -v` to test
without making network requests or waiting for delays.

Use total_timeout in seconds to bound backoff and prevent starting later attempts after the deadline. Set an I/O timeout inside the operation too. The wrapper cannot interrupt a running call.
