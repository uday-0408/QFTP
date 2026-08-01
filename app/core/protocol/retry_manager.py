"""
Retry manager for Secure (Stop-and-Wait) transfer mode.

Tracks retry attempts per packet and decides whether to retry or fail.
Supports both fixed-count and exponential-backoff wait strategies.

Usage::

    rm = RetryManager(max_retries=3, base_delay=1.0, use_backoff=True)

    while not rm.exhausted:
        # send packet / wait for ACK …
        if ack_received:
            rm.reset()
            break
        if rm.should_retry():
            rm.record_attempt()
            delay = rm.next_delay()
            time.sleep(delay)
        else:
            raise TransferError("Max retries exceeded")
"""

import time
from typing import Callable, Optional


class RetryExhaustedError(Exception):
    """Raised when all retry attempts for a packet have been spent."""


class RetryManager:
    """
    Retry policy for Secure mode packet sending.

    Attributes:
        max_retries:  Maximum retry attempts before raising ``RetryExhaustedError``.
        base_delay:   Base wait time in seconds between retries.
        use_backoff:  If ``True``, delay doubles on each attempt (exponential backoff).
        max_delay:    Upper bound on exponential backoff delay (seconds).
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        use_backoff: bool = False,
        max_delay: float = 30.0,
        on_retry: Optional[Callable[[int, int], None]] = None,
    ) -> None:
        """
        Initialise the retry manager.

        Args:
            max_retries:  Maximum number of retry attempts.
            base_delay:   Seconds to wait before the first retry.
            use_backoff:  Enable exponential backoff (delay doubles per attempt).
            max_delay:    Maximum delay when backoff is enabled.
            on_retry:     Optional callback ``(attempt, max_retries)`` called
                          before each retry — useful for UI progress updates.
        """
        self.max_retries: int             = max_retries
        self.base_delay:  float           = base_delay
        self.use_backoff: bool            = use_backoff
        self.max_delay:   float           = max_delay
        self.on_retry:    Optional[Callable[[int, int], None]] = on_retry

        self._attempts:   int = 0

    # ------------------------------------------------------------------
    @property
    def attempts(self) -> int:
        """Number of retry attempts made for the current packet."""
        return self._attempts

    # ------------------------------------------------------------------
    @property
    def exhausted(self) -> bool:
        """``True`` when no more retries are allowed."""
        return self._attempts >= self.max_retries

    # ------------------------------------------------------------------
    def should_retry(self) -> bool:
        """
        Check whether a retry is allowed.

        Returns:
            ``True`` if attempts < max_retries, ``False`` otherwise.
        """
        return self._attempts < self.max_retries

    # ------------------------------------------------------------------
    def record_attempt(self) -> None:
        """
        Record that one retry attempt has been used.

        Calls ``on_retry`` callback if provided.

        Raises:
            RetryExhaustedError: If all retry attempts are already spent.
        """
        if self.exhausted:
            raise RetryExhaustedError(
                f"Max retries ({self.max_retries}) exhausted for this packet."
            )
        self._attempts += 1
        if self.on_retry is not None:
            self.on_retry(self._attempts, self.max_retries)

    # ------------------------------------------------------------------
    def next_delay(self) -> float:
        """
        Return the wait time for the current attempt.

        With backoff enabled: delay = base_delay × 2^(attempt-1), capped at max_delay.
        Without backoff: always returns base_delay.

        Returns:
            Seconds to wait before the next send attempt.
        """
        if not self.use_backoff:
            return self.base_delay
        delay = self.base_delay * (2 ** (self._attempts - 1))
        return min(delay, self.max_delay)

    # ------------------------------------------------------------------
    def reset(self) -> None:
        """
        Reset attempt counter.

        Call this when moving to the next packet after a successful ACK.
        """
        self._attempts = 0

    # ------------------------------------------------------------------
    def wait_and_retry(self) -> None:
        """
        Block for ``next_delay()`` seconds, then record the attempt.

        Convenience method that combines sleeping and recording in one call.

        Raises:
            RetryExhaustedError: If all retries are exhausted.
        """
        delay = self.next_delay()
        time.sleep(delay)
        self.record_attempt()
