import unittest
from unittest.mock import Mock, call, patch
from urllib.error import HTTPError, URLError

from retry import with_retry


def http_error(code):
    return HTTPError("https://example.org", code, "failure", {}, None)


class RetryTests(unittest.TestCase):
    def setUp(self):
        sleep = patch("retry.time.sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def test_transient_failures_then_success(self):
        for error in (http_error(429), http_error(502), http_error(503),
                      http_error(504), TimeoutError(), URLError(TimeoutError())):
            with self.subTest(error=error):
                self.sleep.reset_mock()
                operation = Mock(side_effect=[error, "ok"])
                self.assertEqual(with_retry(operation, idempotent=True), "ok")
                self.assertEqual(operation.call_count, 2)
                self.sleep.assert_called_once()

    def test_exhaustion_preserves_last_response_and_logs_each_retry(self):
        first, second, last = [http_error(503) for _ in range(3)]
        self.addCleanup(last.close)
        operation = Mock(side_effect=[first, second, last])
        with patch("retry.random.uniform", side_effect=[0.2, 0.75]) as jitter:
            with self.assertLogs("retry", level="INFO") as logs:
                with self.assertRaises(HTTPError) as caught:
                    with_retry(operation, idempotent=True, max_attempts=3)
        self.assertIs(caught.exception, last)
        self.assertTrue(first.closed and second.closed)
        self.assertFalse(last.closed)
        self.assertEqual(operation.call_count, 3)
        self.assertEqual(jitter.call_args_list, [call(0, 0.5), call(0, 1.0)])
        self.assertEqual(self.sleep.call_args_list, [call(0.2), call(0.75)])
        self.assertIn("2/3 in 0.200 seconds", logs.output[0])
        self.assertIn("3/3 in 0.750 seconds", logs.output[1])

    def test_no_retry_for_unsafe_operations_or_permanent_failures(self):
        for error, options in [
            (http_error(503), {}),
            (TimeoutError(), {"idempotent": False}),
            (http_error(400), {"idempotent": True}),
            (http_error(500), {"idempotent": True}),
            (URLError("unknown host"), {"idempotent": True}),
            (ValueError(), {"idempotent": True}),
            (TimeoutError(), {"idempotent": True, "max_attempts": 1}),
        ]:
            with self.subTest(error=error, options=options):
                if isinstance(error, HTTPError):
                    self.addCleanup(error.close)
                operation = Mock(side_effect=error)
                with self.assertRaises(type(error)) as caught:
                    with_retry(operation, **options)
                self.assertIs(caught.exception, error)
                operation.assert_called_once_with()
                self.sleep.assert_not_called()

    def test_repeated_timeouts_cap_the_backoff(self):
        operation = Mock(side_effect=TimeoutError)
        with patch("retry.random.uniform", return_value=0) as jitter:
            with self.assertRaises(TimeoutError):
                with_retry(operation, idempotent=True, max_attempts=9)
        self.assertEqual(operation.call_count, 9)
        self.assertEqual(self.sleep.call_count, 8)
        self.assertEqual(
            jitter.call_args_list,
            [call(0, upper) for upper in (0.5, 1, 2, 4, 8, 16, 30, 30)],
        )

    def test_invalid_options_fail_before_calling(self):
        operation = Mock()
        for limit in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                with_retry(operation, max_attempts=limit)
        with self.assertRaises(TypeError):
            with_retry(operation, idempotent="false")
        operation.assert_not_called()


if __name__ == "__main__":
    unittest.main()
