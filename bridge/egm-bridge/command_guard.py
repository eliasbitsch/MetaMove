"""Decides per EGM cycle whether a ROS joint command may reach the robot.

The bridge used to forward any fresh /servo_node/commands target. If RAPID was
stopped at the pendant mid-motion, ROS kept streaming the trajectory; on the
next Play, EGM saw a target far from the arm and drove there at full EGM
dynamics. This guard closes that:

  * commands only pass while RAPID is RUNNING and motors are ON (UNDEFINED
    counts as not ready - fail safe);
  * after any trip, and at bridge start, the guard is DISARMED and only re-arms
    on a command within ``arm_tol_deg`` of the measured pose - a freshly
    planned trajectory or a freshly seeded grab, never a stale far target;
  * while armed, a command more than ``jump_tol_deg`` from the measured pose
    trips it;
  * a gap in the command stream disarms it quietly (no trip, no pause): ROS
    publishes /servo_node/commands TRANSIENT_LOCAL, so a rosbridge reconnect can
    re-deliver an old target, and that must not pass just because it is within
    ``jump_tol_deg``. The next freshly planned command re-arms it.

Disarmed = echo the measured pose, so the robot holds still.
"""
from __future__ import annotations

import math

RAPID_RUNNING = 2   # egm_pb2.EgmRobot.rapidExecState
MOTORS_ON = 1       # egm_pb2.EgmRobot.motorState


class CommandGuard:
    def __init__(self, arm_tol_deg: float = 2.0, jump_tol_deg: float = 15.0) -> None:
        self.arm_tol_deg = arm_tol_deg
        self.jump_tol_deg = jump_tol_deg
        self.armed = False
        self.last_trip: str | None = None

    def decide(self, rapid_state: int, motor_state: int,
               feedback_deg: list[float], command_deg: list[float] | None
               ) -> tuple[list[float], str | None]:
        """Return (joints to send, trip reason or None). Trip reason is only
        returned on the transition armed -> disarmed, so callers act once."""
        ready = rapid_state == RAPID_RUNNING and motor_state == MOTORS_ON
        if not ready:
            return feedback_deg, self._trip(
                f"robot not ready (rapidExecState={rapid_state}, motorState={motor_state})")
        if command_deg is None:
            self.armed = False
            return feedback_deg, None
        # A command that does not cover every measured joint, or holds NaN/inf,
        # must never pass: zip() would silently skip joints and NaN compares
        # False against both tolerances, so it would slip through while armed.
        if (len(command_deg) != len(feedback_deg)
                or not all(math.isfinite(c) for c in command_deg)):
            return feedback_deg, self._trip("invalid command (wrong length or non-finite)")
        dev = max(abs(c - f) for c, f in zip(command_deg, feedback_deg))
        if not self.armed:
            if dev <= self.arm_tol_deg:
                self.armed = True
                self.last_trip = None
                return command_deg, None
            return feedback_deg, None
        if dev > self.jump_tol_deg:
            return feedback_deg, self._trip(f"command {dev:.1f} deg away from the robot")
        return command_deg, None

    def _trip(self, reason: str) -> str | None:
        was = self.armed
        self.armed = False
        self.last_trip = reason
        return reason if was else None


class EgmSourceFilter:
    """Only the robot controller may feed the bridge. EGM is plain UDP on 6511: any
    host on the LAN could otherwise inject EgmRobot packets, which become
    /joint_states (MoveIt plans from them) and the pose the guard compares against.
    Pins ``robot_ip`` if given, else the first sender (ip and port). The controller may
    come back on another source port after a RAPID or controller restart: the same
    address is accepted again once the pinned port has been silent for ``repin_s``."""

    def __init__(self, robot_ip: str = "", repin_s: float = 1.0) -> None:
        self.robot_ip = robot_ip
        self.repin_s = repin_s
        self.last_ok = 0.0
        self.source: tuple[str, int] | None = None
        self.rejected = 0

    def accept(self, addr: tuple[str, int], now: float) -> bool:
        if self.robot_ip and addr[0] != self.robot_ip:
            self.rejected += 1
            return False
        if self.source is None:
            self.source = (addr[0], addr[1])
        elif (addr[0], addr[1]) != self.source:
            if addr[0] != self.source[0] or now - self.last_ok < self.repin_s:
                self.rejected += 1
                return False
            self.source = (addr[0], addr[1])
        self.last_ok = now
        return True
