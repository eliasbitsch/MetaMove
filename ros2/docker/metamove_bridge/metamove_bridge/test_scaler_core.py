from scaler_core import should_send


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

