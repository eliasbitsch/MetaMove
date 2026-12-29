"""Distance-based speed scaler — Quest min-distance -> continuous relay throttle.

Subscribes to /quest/min_distance (std_msgs/Float32, meters) published by the
Unity HumanDistanceHud (nearest human point <-> robot base via the QR spatial
anchor). The HUD shows the same number, so display and speed are consistent.

Maps distance to jtc_servo_relay.live_speed (0..1), continuously:
    dist <= d_near  ->  0.0   (human close -> FREEZE: safety)
    dist >= d_far   ->  1.0   (human far   -> full planned speed)
    linear in between

Smoothing (so Quest/QR tracking jitter doesn't make the robot judder):
  * EMA low-pass on the distance
  * asymmetric slew on live_speed: ramp UP slowly (smooth accel), drop DOWN
    immediately (safety stays reactive). Hard close / stale -> instant 0.

`enabled` param toggles the scaler (control_console: q=on / m=off for manual).
Fail-safe: no distance for stale_timeout s -> 0 (freeze).
"""
from __future__ import annotations

import json
import math
import os
import sys
import threading
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Float32, String
from std_srvs.srv import Trigger
from rcl_interfaces.srv import SetParameters
from rcl_interfaces.msg import Parameter, ParameterType, ParameterValue

# scaler_core lives next to this file; realpath so it resolves from the symlinked install too.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from scaler_core import manual_stop_needed, should_send  # noqa: E402


class DistanceSpeedScaler(Node):
    def __init__(self) -> None:
        super().__init__('distance_speed_scaler')
        self.declare_parameter('enabled', True)
        self.declare_parameter('dist_topic', '/quest/min_distance')
        self.declare_parameter('relay_node', 'joint_trajectory_controller')
        # Lab setup: a workbench keeps people >= ~1 m from the GoFa, so the ramp
        # starts further out. Keep in sync with SafetyHud.speedDistNear/Far.
        self.declare_parameter('d_near', 1.1)        # m -> freeze
        self.declare_parameter('d_far', 2.5)         # m -> full speed
        # Ceiling for live_speed: what "100 %" means. Set from the headset
        # (+/-10 % buttons -> /quest/max_speed); starts at half for safety.
        self.declare_parameter('max_speed', 0.5)
        # PC test mode (robot console): ignore the headset distance and run at
        # max_speed. Removes the proximity slow-down AND the headset-off stop - the
        # operator at the console and the e-stop are the only safety then.
        self.declare_parameter('distance_override', False)
        self.declare_parameter('home_on_manual', True)   # AUTO -> MANUAL drives HOME first
        self.declare_parameter('stale_timeout', 0.5)   # Quest sends at 20 Hz; headset off -> stop within ~1 s
        self.declare_parameter('ema_alpha', 0.3)     # distance smoothing (0..1)
        self.declare_parameter('up_rate', 0.6)       # max live_speed rise /s
        self.declare_parameter('min_delta', 0.01)
        self.declare_parameter('max_rate_hz', 15.0)
        # Safety: when the distance goes stale (e.g. Quest headset removed → app
        # pauses → no distance), cleanly PAUSE the playback so the robot stops;
        # RESUME it when distance returns. Cleaner than just live_speed=0 (which
        # cascades MoveGroup goal timeouts during a long stop).
        self.declare_parameter('pause_playback_on_stale', True)
        self.declare_parameter('playback_node', 'dpp_playback')

        self._lock = threading.Lock()
        self._raw_dist = None
        self._last_t = 0.0
        self._dist_filt = None
        self._v_out = 0.0
        self._last_sent = None
        self._last_send_t = 0.0
        self._log_t = 0.0
        self._tick_dt = 0.05

        self.create_subscription(Float32, self.get_parameter('dist_topic').value,
                                 self._on_dist, 10)
        # In-VR toggle (NearTouchButton -> ScalingModeToggle) flips the scaler on/off
        # over /quest/scaling_enabled, same effect as control_console q/m. True =
        # distance scaling owns live_speed; False = manual (scaler stops driving it).
        self.create_subscription(Bool, '/quest/scaling_enabled', self._on_enable_cmd, 10)
        # publish the effective speed factor back so the Quest HUD can show
        # "Speed %" + "Connected" (heartbeat) — the HUD reflects what the robot
        # actually does, not a local re-computation.
        self._speed_pub = self.create_publisher(Float32, '/robot/speed_factor', 10)
        # The scaler owns max_speed; headset and console send requests and show this.
        self._max_pub = self.create_publisher(Float32, '/robot/max_speed', 10)
        # Compact state for robot_status ("why is it not moving?").
        self._state_pub = self.create_publisher(String, '/robot/scaler_state', 10)
        self.param_cli = self.create_client(
            SetParameters,
            f"/{self.get_parameter('relay_node').value}/set_parameters")
        pb = self.get_parameter('playback_node').value
        self._pause_cli = self.create_client(Trigger, f'/{pb}/pause')
        self._resume_cli = self.create_client(Trigger, f'/{pb}/resume')
        self._start_cli = self.create_client(Trigger, f'/{pb}/start')
        self._home_cli = self.create_client(Trigger, f'/{pb}/home')
        # MANUAL + headset off: abort whatever trajectory the relay is replaying
        # (Home, a confirmed preview) - the playback pause alone does not reach those.
        # jtc_servo_relay offers it relative to its namespace, not below its node name.
        self._relay_stop_cli = self.create_client(Trigger, '/jtc_relay/stop_now')
        self._prev_stale = None
        # Quest "Home" button (singularity rescue): drive the robot to the home pose.
        self.create_subscription(Bool, '/quest/go_home', self._on_go_home, 10)
        self.create_subscription(Float32, '/quest/max_speed', self._on_max_speed, 10)
        # "Automatik" pressed in the headset: start the path (after Home / a stop). The
        # distance still governs the speed - closer than d_near it stays frozen.
        self.create_subscription(Bool, '/quest/start_path', self._on_start_path, 10)
        self._was_paused = None
        self.create_timer(self._tick_dt, self._tick)
        self.get_logger().info(
            f"distance_speed_scaler up — {self.get_parameter('dist_topic').value} "
            f"-> {self.get_parameter('relay_node').value}.live_speed "
            f"(EMA + slew, continuous)")

    def _on_dist(self, msg: Float32) -> None:
        d = float(msg.data)
        # NaN would poison the EMA for good (and _band(NaN) -> NaN live_speed);
        # +inf would read as "nobody near" -> full speed. Drop such readings so
        # the value goes stale and the fail-safe freeze applies.
        if not math.isfinite(d) or d < 0.0:
            return
        with self._lock:
            self._raw_dist = d
            self._last_t = time.monotonic()

    def _on_enable_cmd(self, msg: Bool) -> None:
        on = bool(msg.data)
        was_on = bool(self.get_parameter('enabled').value)
        # rclpy.Parameter (not rcl_interfaces.msg.Parameter, which is imported
        # below for the SetParameters service); value-only ctor infers BOOL.
        self.set_parameters([rclpy.Parameter('enabled', value=on)])
        self.get_logger().info(
            f"scaling_enabled <- {'AUTO' if on else 'MANUELL'} (Quest-Toggle)")
        if was_on and not on and bool(self.get_parameter('home_on_manual').value):
            # MANUAL always starts from HOME (J5 90 deg): a known, collision-free pose for
            # the grab preview instead of wherever the path stopped. Only on the switch -
            # the headset repeats its mode every few seconds.
            self.get_logger().info('MANUELL -> HOME (Startpose fuer die Vorschau)')
            self._on_go_home(Bool(data=True))

    def _on_start_path(self, msg: Bool) -> None:
        if not bool(msg.data):
            return
        # A fresh start always goes HOME first, then the path from its first waypoint.
        if self._start_cli.service_is_ready():
            self._start_cli.call_async(Trigger.Request())
            self._was_paused = False
            self.get_logger().info('START angefordert (Quest Automatik) -> /dpp_playback/start (via HOME)')

    def _on_max_speed(self, msg: Float32) -> None:
        v = min(1.0, max(0.1, float(msg.data)))
        if abs(v - float(self.get_parameter('max_speed').value)) > 1e-3:
            self.set_parameters([rclpy.Parameter('max_speed', value=v)])
            self.get_logger().info(f'max_speed <- {v:.0%} (Quest)')

    def _on_go_home(self, msg: Bool) -> None:
        if not bool(msg.data):
            return
        if self._home_cli.service_is_ready():
            # In MANUAL this node does not drive live_speed, so it may still sit at 0
            # from the last stop and the homing move would never advance. Home then
            # runs at the user's ceiling. In AUTO the distance keeps governing it.
            if not bool(self.get_parameter('enabled').value):
                self._set_live_speed(float(self.get_parameter('max_speed').value))
            self._home_cli.call_async(Trigger.Request())
            self.get_logger().info('HOME angefordert (Quest-Button) -> /dpp_playback/home')
        else:
            self.get_logger().warn('HOME: /dpp_playback/home nicht bereit')

    def _publish_state(self, enabled: bool, override: bool, stale: bool, raw) -> None:
        self._state_pub.publish(String(data=json.dumps({
            'mode': 'AUTO' if enabled else 'MANUAL',
            'override': override,
            'dist': None if (stale or raw is None) else round(float(raw), 3),
            'stale': bool(stale),
            'live_speed': round(float(self._v_out), 3),
            'max_speed': float(self.get_parameter('max_speed').value),
            'd_near': float(self.get_parameter('d_near').value),
        })))

    def _band(self, d: float) -> float:
        dn = float(self.get_parameter('d_near').value)
        df = float(self.get_parameter('d_far').value)
        if d <= dn:
            return 0.0
        if d >= df:
            return 1.0
        return (d - dn) / max(1e-6, df - dn)

    def _tick(self) -> None:
        enabled = bool(self.get_parameter('enabled').value)

        with self._lock:
            raw = self._raw_dist
            age = time.monotonic() - self._last_t if self._last_t else 1e9
        stale = age > float(self.get_parameter('stale_timeout').value)
        override = bool(self.get_parameter('distance_override').value)
        if override:
            stale = False
        self._max_pub.publish(Float32(data=float(self.get_parameter('max_speed').value)))

        # Unified playback gate: pause the path if MANUAL (the IK relay owns
        # /servo_node/commands) OR the distance is stale (human absent / headset off).
        # Resume only in AUTO with a fresh human reading.
        if override:
            # Start/stop belong to the console in PC mode - never auto-resume. Forget
            # the gate state so it re-syncs (e.g. pauses on stale) once override ends.
            self._was_paused = None
        elif bool(self.get_parameter('pause_playback_on_stale').value):
            desired_paused = (not enabled) or stale
            cli = self._pause_cli if desired_paused else self._resume_cli
            # Only latch the new gate state once the call actually went out;
            # otherwise a pause requested while dpp_playback was not (yet) up
            # would never be retried.
            if desired_paused != self._was_paused and cli.service_is_ready():
                self._was_paused = desired_paused
                cli.call_async(Trigger.Request())
                reason = 'MANUELL (IK)' if not enabled else 'keine Distanz (Brille ab?)'
                self.get_logger().info(
                    f'STOP — {reason} → Playback pausiert' if desired_paused
                    else 'WEITER — AUTO + Mensch da → Playback resumed')

        self._publish_state(enabled, override, stale, raw)

        if manual_stop_needed(enabled, override, stale, self._prev_stale):
            self._manual_stop()
        self._prev_stale = stale

        if not enabled:
            now = time.monotonic()
            if now - self._log_t > 2.0:
                self._log_t = now
                self.get_logger().info('MANUELL (Skalierer aus)')
            self._last_sent = None
            self._dist_filt = None
            return

        dn = float(self.get_parameter('d_near').value)
        if override:
            v_target = float(self.get_parameter('max_speed').value)
        elif stale or raw is None:
            v_target = 0.0
            self._dist_filt = None
        else:
            a = float(self.get_parameter('ema_alpha').value)
            self._dist_filt = raw if self._dist_filt is None \
                else a * raw + (1 - a) * self._dist_filt
            v_target = self._band(self._dist_filt) * float(self.get_parameter('max_speed').value)
            if raw <= dn:                      # hard safety on RAW distance
                v_target = 0.0

        # asymmetric slew: up = limited, down = immediate
        up_step = float(self.get_parameter('up_rate').value) * self._tick_dt
        if v_target >= self._v_out:
            self._v_out = min(v_target, self._v_out + up_step)
        else:
            self._v_out = v_target
        v = self._v_out

        # heartbeat the effective speed factor to the HUD every tick
        self._speed_pub.publish(Float32(data=float(v)))

        now = time.monotonic()
        if now - self._log_t > 1.0:
            self._log_t = now
            dtxt = ('PC-OVERRIDE' if override else 'STALE' if stale else
                    (f'{self._dist_filt:.2f} m' if self._dist_filt is not None else '--'))
            self.get_logger().info(f'dist={dtxt}  -> live_speed={v:.3f}')

        if (now - self._last_send_t) < 1.0 / float(self.get_parameter('max_rate_hz').value):
            return
        if not should_send(v, self._last_sent, float(self.get_parameter('min_delta').value),
                           now - self._last_send_t):
            return
        if self._set_live_speed(v):
            self._last_sent = v
            self._last_send_t = now

    def _manual_stop(self) -> None:
        # In MANUAL this node does not drive live_speed, and the playback is already
        # paused, so a Home or confirmed preview move would run on with the headset off.
        sent = []
        if self._relay_stop_cli.service_is_ready():
            self._relay_stop_cli.call_async(Trigger.Request())
            sent.append('relay stop_now')
        if self._pause_cli.service_is_ready():
            self._pause_cli.call_async(Trigger.Request())   # cancels a Home goal
            sent.append('playback pause')
        if self._set_live_speed(0.0):
            sent.append('live_speed 0')
        self.get_logger().warn(
            f"STOP - MANUELL und keine Distanz (Brille ab?) -> {', '.join(sent) or 'nichts erreichbar!'}")

    def _set_live_speed(self, v: float) -> bool:
        if not self.param_cli.service_is_ready():
            return False
        req = SetParameters.Request()
        pr = Parameter()
        pr.name = 'live_speed'
        pr.value = ParameterValue(type=ParameterType.PARAMETER_DOUBLE,
                                  double_value=float(v))
        req.parameters.append(pr)
        self.param_cli.call_async(req)
        return True


def main() -> None:
    rclpy.init()
    node = DistanceSpeedScaler()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
