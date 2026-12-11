from goal_core import abandon_send


class Handle:
    def __init__(self, accepted):
        self.accepted = accepted
        self.cancelled = False

    def cancel_goal_async(self):
        self.cancelled = True


class Future:
    """Minimal rclpy-like future: callbacks run when the result arrives."""

    def __init__(self):
        self._cbs, self._done, self._res = [], False, None

    def add_done_callback(self, cb):
        if self._done:
            cb(self)
        else:
            self._cbs.append(cb)

    def set_result(self, r):
        self._res, self._done = r, True
        for cb in self._cbs:
            cb(self)

    def result(self):
        return self._res


def test_goal_accepted_after_the_timeout_is_cancelled():
    fut, gh = Future(), Handle(accepted=True)
    abandon_send(fut)            # our wait timed out
    fut.set_result(gh)           # server accepts later
    assert gh.cancelled


def test_rejected_goal_is_left_alone():
    fut, gh = Future(), Handle(accepted=False)
    abandon_send(fut)
    fut.set_result(gh)
    assert not gh.cancelled


def test_failed_send_is_ignored():
    fut = Future()
    abandon_send(fut)
    fut.set_result(None)
