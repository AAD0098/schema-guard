"""Bounded retries for urllib calls. See RETRIES.md for usage."""

import logging
import random
import time
from urllib.error import HTTPError, URLError


logger = logging.getLogger(__name__)
RETRYABLE_STATUS = {429, 502, 503, 504}


def with_retry(operation, *, idempotent=False, max_attempts=3):
    """Call operation(), returning its result or propagating the final error.

    Only opt in for operations that can safely be repeated. The attempt
    limit includes the first call. HTTP failures must raise HTTPError.
    """
    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError("max_attempts must be a positive integer")
    if not isinstance(idempotent, bool):
        raise TypeError("idempotent must be a boolean")
    if not idempotent:
        return operation()

    ceiling = 0.5
    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except HTTPError as exc:
            if exc.code not in RETRYABLE_STATUS or attempt == max_attempts:
                raise
            # Release the discarded response before waiting for the next call.
            exc.close()
        except URLError as exc:
            if not isinstance(exc.reason, TimeoutError) or attempt == max_attempts:
                raise
        except TimeoutError:
            if attempt == max_attempts:
                raise

        delay = random.uniform(0, ceiling)
        logger.info("Retrying attempt %d/%d in %.3f seconds", attempt + 1, max_attempts, delay)
        time.sleep(delay)
        ceiling = min(ceiling * 2, 30.0)
