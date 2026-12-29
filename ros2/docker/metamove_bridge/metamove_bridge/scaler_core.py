"""Pure decisions of distance_speed_scaler (no ROS imports, so pytest runs anywhere)."""
from __future__ import annotations


def should_send(v: float, last_sent: float | None, min_delta: float,
                since_sent_s: float = 0.0, resend_s: float = 0.5) -> bool:
    """Send a new live_speed? Small changes are skipped to spare the parameter
    service - but a freeze (0) always goes out, else a robot creeping at a speed
    below min_delta would never be stopped. An unchanged value is repeated every
    resend_s: a relay that restarted or missed a call would otherwise keep its
    old speed for as long as the distance does not change."""
    if last_sent is None or since_sent_s >= resend_s:
        return True
    if v == 0.0 and last_sent != 0.0:
        return True
    return abs(v - last_sent) >= min_delta


def manual_stop_needed(enabled: bool, override: bool, stale: bool,
                       prev_stale: bool | None) -> bool:
    """MANUAL mode and the headset distance just went stale (headset off, app
    paused, link lost): whatever moves the arm right now (Home, a confirmed
    preview) must stop. In AUTO the playback pause already does that."""
    if enabled or override or not stale:
        return False
    return prev_stale is not True
