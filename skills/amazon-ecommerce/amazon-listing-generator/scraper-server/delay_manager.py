"""
Request delay manager — thread-safe rate limiting.

Ported from the delay/batching strategy in 自己ASIN监控-webclaw/main.py.
Enforces 25-35s between requests and 120s pause every 5 requests.
"""
import time
import random
import threading

from config import REQUEST_DELAY_MIN, REQUEST_DELAY_MAX, BATCH_SIZE, BATCH_PAUSE


class DelayManager:
    """Thread-safe delay enforcement for webclaw requests."""

    def __init__(self):
        self._lock = threading.Lock()
        self._request_count = 0
        self._last_request_time = 0.0

    def wait_between_requests(self):
        """Sleep a random interval (25-35s) between individual requests."""
        delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
        time.sleep(delay)

    def pre_request(self):
        """Called BEFORE each webclaw request. Enforces:
        - Minimum delay between requests (25-35s)
        - Batch pause every BATCH_SIZE requests (120s)
        Thread-safe: serializes concurrent callers.
        """
        with self._lock:
            if self._request_count > 0:
                # Enforce minimum delay since last request
                elapsed = time.time() - self._last_request_time
                min_delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
                if elapsed < min_delay:
                    sleep_time = min_delay - elapsed
                    print(f"  [delay] sleeping {sleep_time:.1f}s (min delay {min_delay:.0f}s)")
                    time.sleep(sleep_time)

                # Batch pause
                if self._request_count % BATCH_SIZE == 0:
                    print(f"  [delay] batch pause {BATCH_PAUSE}s (after {self._request_count} requests)")
                    time.sleep(BATCH_PAUSE)

            self._request_count += 1
            self._last_request_time = time.time()

    def reset(self):
        """Reset the request counter (e.g. for a new scraping session)."""
        with self._lock:
            self._request_count = 0
            self._last_request_time = 0.0

    @property
    def request_count(self) -> int:
        return self._request_count


# Global singleton
delay_manager = DelayManager()
