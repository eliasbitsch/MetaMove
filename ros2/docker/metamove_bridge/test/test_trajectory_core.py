import math

import pytest

from trajectory_core import TrajectoryRejected, interpolate, prepare_keys

HOME = [0.0, 0.0, 0.0, 0.0, 1.5708, 0.0]
TOL = math.radians(3.0)


def shifted(d):
    return [HOME[0] + d] + HOME[1:]


def test_plan_from_current_pose_passes():
    keys = prepare_keys([(0.0, HOME), (2.0, shifted(0.5))], HOME, TOL)
    assert keys[0] == (0.0, HOME)


def test_first_point_far_from_robot_is_rejected():
    with pytest.raises(TrajectoryRejected):
        prepare_keys([(0.0, shifted(0.3)), (2.0, shifted(0.5))], HOME, TOL)


def test_start_check_can_be_disabled():
    prepare_keys([(0.0, shifted(0.3)), (2.0, shifted(0.5))], HOME, 0.0)


def test_nan_point_is_rejected():
    with pytest.raises(TrajectoryRejected):
        prepare_keys([(0.0, HOME), (1.0, [float('nan')] + HOME[1:])], HOME, TOL)


def test_no_joint_state_is_rejected():
    with pytest.raises(TrajectoryRejected):
        prepare_keys([(0.0, HOME)], None, TOL)


def test_first_point_in_the_future_starts_from_the_robot():
    keys = prepare_keys([(1.0, shifted(0.2)), (2.0, shifted(0.4))], HOME, TOL)
    assert keys[0] == (0.0, HOME)
    q, _ = interpolate(keys, 0.5)
    assert q[0] == pytest.approx(0.1)   # halfway from the robot to the first point


def test_never_extrapolates_before_the_first_point():
    """The old replay used keys[0] with tc < t0: a negative blend factor drove the
    arm AWAY from the first point."""
    keys = [(1.0, shifted(0.2)), (2.0, shifted(0.4))]
    q, _ = interpolate(keys, 0.0)
    assert q[0] == pytest.approx(0.2)


def test_interpolates_and_holds_the_end():
    keys = prepare_keys([(0.0, HOME), (2.0, shifted(0.4))], HOME, TOL)
    q, ki = interpolate(keys, 1.0)
    assert q[0] == pytest.approx(0.2)
    q, _ = interpolate(keys, 5.0, ki)
    assert q[0] == pytest.approx(0.4)


def test_jump_in_zero_time_is_rejected():
    with pytest.raises(TrajectoryRejected):
        prepare_keys([(0.0, HOME), (0.0, shifted(0.5))], HOME, TOL)
    with pytest.raises(TrajectoryRejected):
        prepare_keys([(0.0, HOME), (1.0, shifted(0.1)), (1.0, shifted(0.5))], HOME, TOL)


def test_repeated_point_is_fine():
    assert len(prepare_keys([(0.0, HOME), (0.0, HOME), (1.0, shifted(0.1))], HOME, TOL)) == 3
