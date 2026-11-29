"""Wall-clock timestamps and monotonic duration utilities."""

from datetime import datetime, timezone
import time


class TimestampGenerator:
    @staticmethod
    def generate_timestamp() -> str:
        """Return a UTC ISO-8601 timestamp suitable for database storage."""
        return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def get_monotonic() -> float:
        """Return a monotonic clock value for measuring elapsed time."""
        return time.monotonic()
