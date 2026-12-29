"""Pure trajectory checks and interpolation for jtc_servo_relay (no ROS imports,
so pytest runs on any machine)."""
from __future__ import annotations

import math

Keys = list[tuple[float, list[float]]]


class TrajectoryRejected(ValueError):
    pass


def prepare_keys(raw: Keys, current: list[float] | None, start_tol_rad: float) -> Keys:
    """Validate a planned trajectory against the robot's measured pose.

    * every time and joint value must be finite (NaN would reach the EGM bridge);
    * a first point at t > 0 means "get there by t" (JointTrajectoryController
      semantics): the current pose is prepended at t = 0, so the replay
      interpolates from the robot instead of extrapolating backwards;
    * two points at the same time must be the same pose, and the trajectory must take
      time: a move in zero time would go out as one step, past the TCP-speed cap;
    * a first point at t = 0 must be the current pose (within start_tol_rad):
      otherwise the first command would be a jump. start_tol_rad <= 0 = off.
    """
    if not raw:
        raise TrajectoryRejected('empty trajectory')
    for t, q in raw:
        if not math.isfinite(t) or not all(math.isfinite(v) for v in q):
            raise TrajectoryRejected('trajectory holds NaN/inf')
    if any(b[0] < a[0] for a, b in zip(raw, raw[1:])):
        raise TrajectoryRejected('trajectory time goes backwards')
    keys = [(t, list(q)) for t, q in raw]
    if current is None:
        raise TrajectoryRejected('no current joint state')
    if keys[0][0] > 0.0:
        keys.insert(0, (0.0, list(current)))
    elif start_tol_rad > 0:
        dev = max(abs(a - b) for a, b in zip(keys[0][1], current))
        if dev > start_tol_rad:
            raise TrajectoryRejected(
                f'trajectory starts {math.degrees(dev):.1f} deg away from the robot')
    for (t0, q0), (t1, q1) in zip(keys, keys[1:]):
        if t1 - t0 < 1e-6 and max(abs(a - b) for a, b in zip(q0, q1)) > 1e-4:
            raise TrajectoryRejected(f'trajectory jumps in zero time at t = {t0:.3f} s')
    return keys


def interpolate(keys: Keys, tc: float, ki: int = 0) -> tuple[list[float], int]:
    """Joint positions at trajectory time tc. Returns (q, new key index); never
    extrapolates outside the keyframes."""
    while ki + 1 < len(keys) and keys[ki + 1][0] <= tc:
        ki += 1
    t0, q0 = keys[ki]
    t1, q1 = keys[min(ki + 1, len(keys) - 1)]
    if t1 <= t0:
        return list(q1), ki
    a = min(1.0, max(0.0, (tc - t0) / (t1 - t0)))
    return [x0 + a * (x1 - x0) for x0, x1 in zip(q0, q1)], ki
