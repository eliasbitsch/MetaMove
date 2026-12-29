"""One outstanding service request at a time, without getting stuck (no ROS imports).

An rclpy future whose server dies never completes. A plain "in flight" flag then stays
set for good and the node is silent until it is restarted. Here a request expires after
``timeout_s``; its late answer carries an old token and is ignored.
"""
from __future__ import annotations


class SingleFlight:
    def __init__(self, timeout_s: float = 1.0) -> None:
        self.timeout_s = timeout_s
        self._token = 0
        self._since: float | None = None

    def begin(self, now: float) -> int | None:
        """Token for a new request, or None while another one is still pending."""
        if self._since is not None and now - self._since < self.timeout_s:
            return None
        self._token += 1
        self._since = now
        return self._token

    def is_current(self, token: int) -> bool:
        return self._since is not None and token == self._token

    def finish(self, token: int) -> bool:
        """The answer for ``token`` arrived. False = expired or cancelled, ignore it."""
        if not self.is_current(token):
            return False
        self._since = None
        return True

    def cancel(self) -> None:
        """Forget the pending request; its answer will be ignored."""
        self._since = None
