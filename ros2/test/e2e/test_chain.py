"""End-to-end test of the ROS side without robot and headset.

Real parts: launch/metamove_real.launch.py (MoveIt, relays, scaler, rosbridge, ROS-TCP) and
the EGM bridge. Simulated: the controller's EGM channel (controller_sim.py) and the headset
on the ROS-TCP link (fake_quest.py).

Run inside the ROS container with the repository mounted at /repo:

    pip install --break-system-packages --ignore-installed cbor2 roslibpy protobuf
    pytest -v /repo/ros2/test/e2e/test_chain.py

It opens its own ports (9090, 10000, 6515): never run it next to a live stack.
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

rclpy = pytest.importorskip("rclpy")
from geometry_msgs.msg import PoseStamped  # noqa: E402
from std_msgs.msg import Bool, Float32, Float64MultiArray, String  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from controller_sim import query  # noqa: E402
from fake_quest import FakeQuest  # noqa: E402

LOG = Path("/tmp/metamove_e2e")


def wait_for(cond, timeout: float, what: str):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        r = cond()
        if r:
            return r
        time.sleep(0.1)
    raise AssertionError(f"timeout: {what}")


def joints() -> list[float]:
    return query({"cmd": "status"})["joints"]


def moved(seconds: float) -> float:
    """Largest joint change [deg] within the given time."""
    a = joints()
    time.sleep(seconds)
    return max(abs(x - y) for x, y in zip(a, joints()))


class Rig:
    distance: float | None = 3.0      # None = headset off, nothing is published
    auto = True

    def __init__(self) -> None:
        q = self.q = FakeQuest(timeout=90)
        for topic, cls in (("/quest/min_distance", Float32), ("/quest/scaling_enabled", Bool),
                           ("/quest/start_path", Bool), ("/quest/go_home", Bool),
                           ("/quest/max_speed", Float32), ("/metamove/preview_target", PoseStamped),
                           ("/metamove/preview_cmd", String)):
            q.publisher(topic, cls)
        for topic, cls in (("/robot/status", String), ("/robot/speed_factor", Float32),
                           ("/metamove/preview_state", String), ("/robot/safety_box", Float64MultiArray),
                           ("/metamove/preview_joints", Float64MultiArray)):
            q.subscribe(topic, cls)
        q.stream("/quest/min_distance",
                 lambda: None if self.distance is None else Float32(data=self.distance), 20)

    def mode(self, auto: bool) -> None:
        self.q.send("/quest/scaling_enabled", Bool(data=auto))

    def status(self) -> dict:
        m = self.q.last("/robot/status", 2.0)
        return json.loads(m.data) if m else {}


@pytest.fixture(scope="module")
def rig():
    LOG.mkdir(exist_ok=True)
    py = sys.executable
    cmds = {
        "launch": ["ros2", "launch", "metamove_bridge", "metamove_real.launch.py"],
        "sim": [py, "-u", str(HERE / "controller_sim.py"), "--bridge-port", "6515"],
        "bridge": ["sh", "-c", f"while :; do {py} -u {REPO}/bridge/egm-bridge/egm_bridge_servo.py "
                               "--host 127.0.0.1 --port 6515 --rosbridge-host 127.0.0.1; sleep 1; done"],
    }
    procs = [subprocess.Popen(c, stdout=open(LOG / f"{n}.log", "w"), stderr=subprocess.STDOUT,
                              start_new_session=True) for n, c in cmds.items()]
    try:
        r = Rig()
        wait_for(lambda: r.status().get("reason"), 90, "/robot/status")
        wait_for(lambda: "EGM" not in r.status().get("reason", "EGM"), 60, "EGM bridge up")
        r.q.send("/quest/max_speed", Float32(data=1.0))
        yield r
    finally:
        for p in procs:
            os.killpg(p.pid, signal.SIGINT)
        time.sleep(3)
        for p in procs:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def test_nothing_moves_before_start(rig):
    """AUTO, somebody far away and headset on: still no motion without a start command."""
    rig.mode(True)
    time.sleep(3.0)
    assert moved(2.0) < 0.05
    assert "START via HOME" not in (LOG / "launch.log").read_text(errors="ignore")


def test_start_drives_the_path(rig):
    rig.mode(True)
    rig.q.send("/quest/start_path", Bool(data=True))
    wait_for(lambda: moved(0.5) > 0.5, 40, "path motion after start")


def test_close_human_freezes_and_far_human_releases(rig):
    rig.distance = 0.9
    time.sleep(1.0)
    assert moved(1.5) < 0.1
    assert rig.q.last("/robot/speed_factor").data == 0.0
    rig.distance = 3.0
    wait_for(lambda: moved(0.5) > 0.5, 15, "motion after stepping back")


def test_headset_off_stops_the_path(rig):
    rig.distance = None
    time.sleep(1.5)
    assert moved(1.5) < 0.1
    rig.distance = 3.0
    wait_for(lambda: moved(0.5) > 0.5, 30, "motion after headset on")


def test_manual_home_stops_when_the_headset_comes_off(rig):
    """MANUAL: the scaler does not drive live_speed, so the relay itself has to be stopped."""
    wait_for(lambda: max(abs(a - b) for a, b in zip(joints(), [0, 0, 0, 0, 90, 0])) > 15, 60,
             "arm away from home")
    rig.mode(False)                                   # drives HOME
    wait_for(lambda: moved(0.3) > 0.2, 15, "homing started")
    rig.distance = None
    wait_for(lambda: "STOP NOW requested" in (LOG / "launch.log").read_text(errors="ignore"), 3,
             "stop_now at the relay")
    time.sleep(0.7)
    assert moved(1.5) < 0.1
    rig.distance = 3.0


def test_preview_survives_a_move_group_crash(rig):
    rig.q.send("/quest/go_home", Bool(data=True))
    wait_for(lambda: max(abs(a - b) for a, b in zip(joints(), [0, 0, 0, 0, 90, 0])) < 0.5, 60, "at home")
    x = [0.0]

    def handle():
        x[0] += 0.0005
        m = PoseStamped()
        m.header.frame_id = "base_link"
        m.pose.position.z = 0.05 * (x[0] % 1)
        m.pose.orientation.w = 1.0
        return m
    stop = rig.q.stream("/metamove/preview_target", handle, 30)
    try:
        wait_for(lambda: rig.q.last("/metamove/preview_joints", 0.5), 15, "preview")
        subprocess.run(["pkill", "-9", "-f", "lib/moveit_ros_move_group/move_group"], check=True)
        wait_for(lambda: rig.q.last("/metamove/preview_joints", 0.5) is None, 5, "preview gone")
        wait_for(lambda: rig.q.last("/metamove/preview_joints", 0.5), 40, "preview back after the restart")
    finally:
        stop.set()


def test_confirm_moves_the_robot(rig):
    before = joints()
    rig.q.send("/metamove/preview_cmd", String(data="confirm"))
    wait_for(lambda: json.loads(rig.q.last("/metamove/preview_state").data)["state"] == "done", 40, "move done")
    assert max(abs(a - b) for a, b in zip(before, joints())) > 0.2


def test_no_joint_states_without_the_robot(rig):
    """The last pose must not go on with fresh time stamps once the controller is silent."""
    rclpy.init()
    node = rclpy.create_node("e2e_probe")
    from sensor_msgs.msg import JointState
    seen: list[float] = []
    node.create_subscription(JointState, "/joint_states", lambda _m: seen.append(time.monotonic()), 10)

    def rate(seconds):
        seen.clear()
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)
        return len(seen) / seconds
    try:
        rate(2.0)
        assert rate(2.0) > 20
        query({"cmd": "set", "egm": False})
        rate(2.0)
        assert rate(2.0) == 0
        wait_for(lambda: rig.status().get("reason") == "no EGM packets from the controller", 5, "status")
        query({"cmd": "set", "egm": True})
        rate(1.0)
        assert rate(2.0) > 20
    finally:
        node.destroy_node()
        rclpy.shutdown()


def test_no_command_ever_jumped(rig):
    assert query({"cmd": "status"})["max_cmd_jump_deg"] < 5.0
