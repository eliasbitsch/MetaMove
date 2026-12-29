from scaler_core import manual_stop_needed, should_send


def test_first_value_is_sent():
    assert should_send(0.3, None, 0.01)


def test_small_change_is_skipped():
    assert not should_send(0.305, 0.3, 0.01)


def test_freeze_is_always_sent():
    """last_sent 0.005 (band x max_speed just outside d_near), then the human
    steps in: 0 differs by less than min_delta and was never sent."""
    assert should_send(0.0, 0.005, 0.01)


def test_repeated_zero_is_not_resent():
    assert not should_send(0.0, 0.0, 0.01)


def test_manual_headset_off_stops_once():
    assert manual_stop_needed(False, False, True, False)
    assert not manual_stop_needed(False, False, True, True)


def test_manual_stop_at_startup_without_headset():
    assert manual_stop_needed(False, False, True, None)


def test_auto_or_override_or_fresh_does_not_stop():
    assert not manual_stop_needed(True, False, True, False)
    assert not manual_stop_needed(False, True, True, False)
    assert not manual_stop_needed(False, False, False, True)


def test_unchanged_value_is_repeated():
    """A restarted relay comes back with live_speed 0 (robot_profile.yaml) - and one
    that missed the freeze would keep moving."""
    assert not should_send(0.5, 0.5, 0.01, since_sent_s=0.4)
    assert should_send(0.5, 0.5, 0.01, since_sent_s=0.5)
    assert should_send(0.0, 0.0, 0.01, since_sent_s=0.6)
