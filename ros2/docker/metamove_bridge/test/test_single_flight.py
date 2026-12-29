from single_flight import SingleFlight


def test_only_one_request_at_a_time():
    f = SingleFlight(1.0)
    t = f.begin(0.0)
    assert t is not None and f.begin(0.5) is None
    assert f.finish(t) and f.begin(0.6) is not None


def test_a_dead_server_does_not_block_forever():
    f = SingleFlight(1.0)
    old = f.begin(0.0)
    new = f.begin(1.0)
    assert new is not None
    assert not f.finish(old)          # late answer of the expired request
    assert f.is_current(new) and f.finish(new)


def test_cancel_drops_the_pending_answer():
    f = SingleFlight(1.0)
    t = f.begin(0.0)
    f.cancel()
    assert not f.finish(t) and f.begin(0.1) is not None
