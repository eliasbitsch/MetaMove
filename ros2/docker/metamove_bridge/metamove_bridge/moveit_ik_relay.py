"""
MoveIt-IK relay — Unity-pose-target → joint-positions, bypassing moveit_servo.

Subscribes:
  /metamove/ik_target    geometry_msgs/PoseStamped   (target TCP pose in base_link)
Publishes:
  /servo_node/commands   std_msgs/Float64MultiArray  (6 joint positions in rad)

Calls MoveIt2's /compute_ik service for each incoming target. This bypasses
moveit_servo entirely (which has a known PSM-bootstrap deadlock with sim
joint sources in jazzy), while still using MoveIt's KDL/TracIK kinematics
plugin — so the IK solution itself is the same one Servo would compute.

For real-EGM path: same node, real /joint_states comes from EGM bridge,
solutions still go to /servo_node/commands → Unity → EGM controller.

Safety box (base_link, metres, TCP = tool0): the grab target is clamped into
[safety_box_min, safety_box_max] before IK, and every slew-limited command is
FK-checked before it goes out. The joint-space path between two in-box poses
can bow out of the box; such a command is dropped, the EGM bridge falls back to
echoing the robot's own pose, and the arm holds. Enforced here, not in Unity,
so it holds whatever frame bugs the headset side has. Live-tunable:
  ros2 param set /moveit_ik_relay safety_box_max "[0.8, 0.3, 0.95]"
"""
from __future__ import annotations

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSDurabilityPolicy
from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray
from moveit_msgs.srv import GetPositionFK, GetPositionIK
from moveit_msgs.msg import PositionIKRequest, RobotState

import os
import sys

# preview_core lives next to this file; realpath so it resolves from the symlinked install too.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from preview_core import ordered_joints, pose_is_valid  # noqa: E402
from single_flight import SingleFlight  # noqa: E402


JOINT_NAMES = ['joint_1', 'joint_2', 'joint_3', 'joint_4', 'joint_5', 'joint_6']


class MoveItIkRelay(Node):
    def __init__(self) -> None:
        super().__init__('moveit_ik_relay')

        self._latest_state = [0.0, 0.0, -0.7854, 0.0, -0.7854, 0.0]
        self._latest_target: PoseStamped | None = None

        # Freshness gate: if no grab target arrives for target_timeout s, this node
        # goes SILENT so the playback relay (jtc_servo_relay) owns /servo_node/commands
        # in AUTO mode. In MANUAL the Unity IKTargetPosePublisher streams ~50 Hz.
        self.declare_parameter('target_timeout', 0.3)
        # Safety slew on the REAL robot: cap each joint's commanded speed so a fast
        # hand move or a near-singularity IK jump can't snap the GoFa.
        self.declare_parameter('max_joint_speed', 0.3)   # rad/s per joint (raise once trusted)
        # FAIL-SAFE: never command unless we have a FRESH actual robot pose to seed
        # the slew from. Without it the seed is the stale default -> the real robot
        # would jump from its true pose to the default on the first command.
        self.declare_parameter('joint_state_timeout', 0.5)
        # Default box: in front of the robot, around what the taught waypoints
        # (dpp_waypoints.yaml) reach - x 0.57..0.70, z 0.40..0.90 - with room to move.
        self.declare_parameter('safety_box_enabled', True)
        self.declare_parameter('safety_box_min', [0.35, -0.30, 0.40])
        self.declare_parameter('safety_box_max', [0.75, 0.30, 0.95])
        # Slack for the per-command FK check (the target itself is clamped exactly).
        self.declare_parameter('safety_box_margin', 0.03)
        self._clamp_warn_t = 0.0
        self._target_time = 0.0
        self._joint_state_time = 0.0
        self._last_cmd: list[float] | None = None
        self._active = False
        self._tick_dt = 1.0 / 50.0
        # One IK + FK round at a time; expires so a move_group restart cannot block MANUAL.
        self._flight = SingleFlight(timeout_s=1.0)

        # Match MoveIt's standard sensor_data QoS for /joint_states.
        self.create_subscription(JointState, '/joint_states',
                                  self._on_joint_state,
                                  QoSProfile(depth=1,
                                             reliability=QoSReliabilityPolicy.BEST_EFFORT,
                                             durability=QoSDurabilityPolicy.VOLATILE))

        # Unity publishes RELIABLE/VOLATILE (default ROS-TCP-Connector).
        self.create_subscription(PoseStamped, '/metamove/ik_target',
                                  self._on_target, 10)

        # Must match jtc_servo_relay: rosbridge's subscription (feeding the Windows
        # EGM bridge) requests TRANSIENT_LOCAL durability — a volatile publisher is
        # silently incompatible (QoS warning, no data reaches the real robot).
        cmd_qos = QoSProfile(depth=10,
                             reliability=QoSReliabilityPolicy.RELIABLE,
                             durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)
        self.cmd_pub = self.create_publisher(Float64MultiArray,
                                              '/servo_node/commands', cmd_qos)

        self.ik_cli = self.create_client(GetPositionIK, '/compute_ik')
        self.fk_cli = self.create_client(GetPositionFK, '/compute_fk')
        # The box this node enforces, for the headset visualisation (SafetyBoxVisual):
        # [min x, y, z, max x, y, z] in base_link, 1 Hz - Unity never has its own copy.
        self._box_pub = self.create_publisher(Float64MultiArray, '/robot/safety_box', 10)
        self.create_timer(1.0, self._publish_box)
        self.get_logger().info('Waiting for /compute_ik service...')
        while not self.ik_cli.wait_for_service(timeout_sec=2.0):
            self.get_logger().info('Still waiting for /compute_ik...')

        self.create_timer(self._tick_dt, self._tick)  # 50 Hz IK rate
        box = (self.get_parameter('safety_box_min').value, self.get_parameter('safety_box_max').value)
        self.get_logger().info(
            'MoveIt IK relay ready (50 Hz, freshness-gated + slew-limited, safety box '
            f"{'ON ' + str(box) if self.get_parameter('safety_box_enabled').value else 'OFF'}).")

    def _on_joint_state(self, msg: JointState) -> None:
        # Cache latest joint positions for IK seed + slew base.
        # A message without all six joints must not refresh the timestamp: the pose
        # would count as measured although it is still the default.
        q = ordered_joints(msg.name, msg.position, JOINT_NAMES)
        if q is None:
            return
        self._latest_state = q
        self._joint_state_time = self.get_clock().now().nanoseconds * 1e-9

    def _on_target(self, msg: PoseStamped) -> None:
        p, o = msg.pose.position, msg.pose.orientation
        if not pose_is_valid((p.x, p.y, p.z), (o.x, o.y, o.z, o.w)):
            # Dropped, not clamped: NaN passes the box clamp. The target then goes
            # stale and the relay falls silent.
            self.get_logger().warn('ik_target with NaN/inf or zero quaternion dropped',
                                   throttle_duration_sec=1.0)
            return
        self._latest_target = msg
        self._target_time = self.get_clock().now().nanoseconds * 1e-9

    def _tick(self) -> None:
        now = self.get_clock().now().nanoseconds * 1e-9
        fresh = (self._latest_target is not None
                 and (now - self._target_time)
                 < float(self.get_parameter('target_timeout').value))
        if not fresh:
            # No live grab target → go silent so the playback relay owns the bus (AUTO).
            self._active = False
            self._last_cmd = None
            return
        # FAIL-SAFE: refuse to command without a fresh ACTUAL robot pose to seed from.
        if (now - self._joint_state_time) >= float(self.get_parameter('joint_state_timeout').value):
            if self._active:
                self.get_logger().warn(
                    'IK idle: /joint_states stale — no real robot pose, refusing to command.')
            self._active = False
            self._last_cmd = None
            return
        token = self._flight.begin(now)
        if token is None:
            return

        req = GetPositionIK.Request()
        req.ik_request = PositionIKRequest()
        req.ik_request.group_name = 'manipulator'
        req.ik_request.pose_stamped = self._clamped(self._latest_target)
        req.ik_request.timeout.sec = 0
        req.ik_request.timeout.nanosec = 50_000_000  # 50 ms
        req.ik_request.avoid_collisions = True

        seed = RobotState()
        seed.joint_state = JointState()
        seed.joint_state.name = list(JOINT_NAMES)
        seed.joint_state.position = list(self._latest_state)
        req.ik_request.robot_state = seed

        future = self.ik_cli.call_async(req)
        future.add_done_callback(lambda f: self._on_ik_response(f, token))

    def _publish_box(self) -> None:
        if not self.get_parameter('safety_box_enabled').value:
            return
        lo, hi = self._box()
        self._box_pub.publish(Float64MultiArray(data=[float(v) for v in lo + hi]))

    def _box(self):
        return (list(self.get_parameter('safety_box_min').value),
                list(self.get_parameter('safety_box_max').value))

    def _clamped(self, target: PoseStamped) -> PoseStamped:
        if not self.get_parameter('safety_box_enabled').value:
            return target
        lo, hi = self._box()
        p = target.pose.position
        c = [min(max(v, lo[i]), hi[i]) for i, v in enumerate((p.x, p.y, p.z))]
        if c != [p.x, p.y, p.z]:
            now = self.get_clock().now().nanoseconds * 1e-9
            if now - self._clamp_warn_t > 1.0:
                self._clamp_warn_t = now
                self.get_logger().warn(
                    f'target ({p.x:.2f},{p.y:.2f},{p.z:.2f}) outside safety box -> clamped to '
                    f'({c[0]:.2f},{c[1]:.2f},{c[2]:.2f})')
        out = PoseStamped()
        out.header = target.header
        out.pose.orientation = target.pose.orientation
        out.pose.position.x, out.pose.position.y, out.pose.position.z = c
        return out

    def _on_ik_response(self, future, token: int) -> None:
        if not self._flight.is_current(token):
            return  # answer to an expired request
        try:
            resp = future.result()
        except Exception as e:
            self.get_logger().warn(f'IK call failed: {e}')
            self._flight.finish(token)
            return
        if resp.error_code.val != 1:  # SUCCESS
            self._flight.finish(token)
            return  # silent — happens normally near singularities / out of reach
        sol = resp.solution.joint_state
        target = [0.0] * 6
        for i, name in enumerate(sol.name):
            if name in JOINT_NAMES:
                idx = JOINT_NAMES.index(name)
                if i < len(sol.position):
                    target[idx] = sol.position[i]

        # Re-check freshness: the target may have gone stale during the async IK call.
        now = self.get_clock().now().nanoseconds * 1e-9
        if (now - self._target_time) >= float(self.get_parameter('target_timeout').value):
            self._flight.finish(token)
            return

        # Seed the slew from the ACTUAL robot pose on (re)activation, so switching
        # AUTO->MANUAL never jumps from a stale command into the live grab.
        if not self._active or self._last_cmd is None:
            self._last_cmd = list(self._latest_state)
            self._active = True
            self.get_logger().info(
                f'IK ACTIVE — seed from /joint_states {[round(x, 3) for x in self._last_cmd]}')

        # Safety slew: bound each joint's per-tick change (rad/s -> rad/tick).
        step = float(self.get_parameter('max_joint_speed').value) * self._tick_dt
        cmd = []
        for i in range(6):
            d = max(-step, min(step, target[i] - self._last_cmd[i]))
            cmd.append(self._last_cmd[i] + d)
        if not self.get_parameter('safety_box_enabled').value:
            self._flight.finish(token)
            self._last_cmd = cmd
            self._publish(cmd)
            return

        # FK-check the actual command: the slew path is joint-space, not a straight TCP line.
        fk = GetPositionFK.Request()
        fk.header.frame_id = 'base_link'
        fk.fk_link_names = ['tool0']
        fk.robot_state.joint_state = JointState(name=list(JOINT_NAMES), position=list(cmd))
        if not self.fk_cli.service_is_ready():
            # Without the check there is no proof the step is safe: drop it and hold.
            self._flight.finish(token)
            self.get_logger().warn('/compute_fk not ready - command dropped', throttle_duration_sec=1.0)
            return
        self.fk_cli.call_async(fk).add_done_callback(lambda f, c=cmd: self._on_fk_check(f, c, token))

    def _on_fk_check(self, future, cmd: list[float], token: int) -> None:
        if not self._flight.finish(token):
            return
        try:
            p = future.result().pose_stamped[0].pose.position
        except Exception as e:  # no FK answer = no proof it is safe
            self.get_logger().warn(f'FK check failed ({e}) - command dropped')
            return
        lo, hi = self._box()
        m = float(self.get_parameter('safety_box_margin').value)
        if any(not (lo[i] - m <= v <= hi[i] + m) for i, v in enumerate((p.x, p.y, p.z))):
            now = self.get_clock().now().nanoseconds * 1e-9
            if now - self._clamp_warn_t > 1.0:
                self._clamp_warn_t = now
                self.get_logger().warn(
                    f'command would put TCP at ({p.x:.2f},{p.y:.2f},{p.z:.2f}) outside safety box - dropped, holding')
            # Re-seed from the real pose next tick so the slew never builds on a dropped step.
            self._active = False
            self._last_cmd = None
            return
        self._last_cmd = cmd
        self._publish(cmd)

    def _publish(self, cmd: list[float]) -> None:
        msg = Float64MultiArray()
        msg.data = cmd
        self.cmd_pub.publish(msg)


def main() -> None:
    rclpy.init()
    node = MoveItIkRelay()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
