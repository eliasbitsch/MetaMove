"""Action-goal helpers without ROS imports (tested in test_goal_core.py)."""
from __future__ import annotations


def cancel_if_accepted(send_future) -> None:
    """Done-callback for a send_goal future we stopped waiting for: a goal the
    server accepts after our timeout would otherwise move the robot with no
    handle anyone could cancel."""
    try:
        gh = send_future.result()
    except Exception:  # noqa: BLE001 - a failed send moves nothing
        return
    if gh is not None and getattr(gh, 'accepted', False):
        gh.cancel_goal_async()


def abandon_send(send_future) -> None:
    """Give up on a send that timed out: cancel the goal if it is accepted later."""
    send_future.add_done_callback(cancel_if_accepted)
