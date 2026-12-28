# MetaMove

Mixed-reality teleoperation and digital twin for the **ABB GoFa CRB 15000** collaborative robot, driven from a **Meta Quest 3** through hand tracking, with **ROS 2 Jazzy + MoveIt Servo** providing inverse kinematics, collision checking, and planning.

The robot listens on **EGM (Externally Guided Motion)** at 250 Hz. Quest sends pose targets over the LAN, ROS computes the joint commands, a standalone Python bridge translates them to the EGM wire format over UDP, and the controller follows. RAPID stays minimal - one mode, one loop.

---

## Demo

![MetaMove concept](docs/images/concept.png)

| Physical setup | Safety zones |
|---|---|
| ![Physical setup](docs/images/setup.png) | ![Distance-based safety zones](docs/images/zones.png) |

**Videos** (tracked via Git LFS):

- ▶️ [Full demo — Quest 3 to real GoFa teleoperation](docs/images/MetaMove.mp4)
- ▶️ [In-headset HUD and safety overlay](docs/images/hud.mp4)

---

## Architecture

```
  ┌───────────────────────────────────────────────────┐
  │  Meta Quest 3 (Unity AR build)                    │
  │    Hand tracking · Passthrough · Spatial Anchors  │
  └────────────┬──────────────────────────────────────┘
               │ ros-tcp-connector  (PoseStamped / TwistStamped)
               ▼
  ┌───────────────────────────────────────────────────┐
  │  ROS 2 Jazzy   (Docker, in WSL2)                  │
  │    move_group · moveit_servo · rosbridge · rviz   │
  │    inverse kinematics + collision + singularity   │
  └────────────┬──────────────────────────────────────┘
               │ ros-tcp-connector  (Float64MultiArray joint targets)
               ▼
  ┌───────────────────────────────────────────────────┐
  │  Python EGM bridge  (bridge/egm-bridge/)          │
  │    egm_bridge_servo.py: rosbridge <-> EGM/UDP     │
  └────────────┬──────────────────────────────────────┘
               │ EGM UDP @ 250 Hz   (protobuf, EgmSensor)
               ▼
  ┌───────────────────────────────────────────────────┐
  │  ABB OmniCore Controller (RW 7.20, real or VC)    │
  │    MetaMoveCore.mod:  EGMActJoint + EGMRunJoint   │
  └───────────────────────────────────────────────────┘
```

Design choices, with rationale:

- **No mode switching in RAPID.** The robot stays in joint-EGM forever. All IK is solved client-side by MoveIt Servo. This avoids the EGMStop / EGMReset / EGMActX dance and the configuration-jump that plagues pose-mode teleop.
- **Hot path stays off WSL.** WSL2 mirrored networking drops UDP from real hardware. The 250 Hz EGM loop runs as a native Windows process (or a Linux server build). Only TCP traffic crosses into WSL.
- **ROS is the brain, the Python bridge is the courier.** Unity owns the AR rendering and hand input; a standalone Python bridge (`bridge/egm-bridge/`) owns the EGM wire format and the last-mile UDP to the controller. ROS owns planning, IK, monitoring, and rosbag logging.
- **Unity for the headset, Python for the wire.** The Unity project is the Quest 3 AR client; the EGM link to the controller runs as a small standalone Python bridge, so the 250 Hz UDP loop stays off the headset and off WSL.

---

## Documentation

A full technical manual lives in [`docs/`](docs/) and covers the three
core subsystems plus a complete **build-it-yourself** guide (the simulation path needs no
robot and no headset):

- [Overview & architecture](docs/index.md)
- [Installation & setup](docs/installation.md)
- [Reproduction guide](docs/reproduce.md) - step-by-step rebuild
- [Distance-based speed scaling](docs/01_distance_speed_scaling.md)
- [Pinch-and-move end-effector control](docs/02_pinch_move_teleop.md)
- [Dashboard and HMI](docs/03_dashboard_hmi.md)
- [Reference](docs/reference.md) - topics, parameters, ports, glossary

Build it as a browsable site or a single PDF (pure-Python, no LaTeX needed):

```bash
cd docs
pip install -r requirements.txt
sphinx-build -b html  . _build/html     # HTML
sphinx-build -b rinoh . _build/pdf      # -> MetaMove-Technical-Documentation.pdf
```

A pre-built PDF is checked in at the repository root:
[`MetaMove-Technical-Documentation.pdf`](MetaMove-Technical-Documentation.pdf).

---

## Repository layout

| Path | What lives here |
|---|---|
| `unity-quest/` | Unity 6 project: Quest 3 AR app (hand tracking, HMI, safety), MR scene |
| `ros2/` | ROS 2 Jazzy workspace, docker stack, MoveIt config, Servo launch |
| `robotstudio/` | RAPID modules, RobotStudio station, controller backups, helper scripts |
| `bridge/` | Python EGM/UDP bridge + operator consoles (`egm-bridge/`) and an EGM mock (`egm-mock/`) |
| `docs/` | AR markers, documentation, drawings, technical manual, demo media |

---

## Components

### Unity (`unity-quest/`)

Unity 6 project targeting the Quest 3 with Meta XR SDK + URDF Importer + ros-tcp-connector. Hand tracking and passthrough are first-class.

An optional **in-Unity EGM client** lives in `Assets/MetaMove/Scripts/Robot/EGM/` (early bring-up path; the real GoFa is driven by the standalone Python bridge below):
- `EgmClient.cs` - UDP socket, background RX thread, joint and pose send paths
- `EgmMessages.cs` - minimal protobuf encoder/decoder for `egm.proto`
- `EgmRobotSink.cs` - adapts the client to the gesture pipeline

**ROS bridge** lives in `Assets/MetaMove/Scripts/Robot/Ros/`:
- `RosBridgeBootstrap.cs` - configures the `ROSConnection` singleton
- `JointStatePublisher.cs` - EGM feedback (deg) → `/joint_states` (rad, 50 Hz)
- `ServoCommandSubscriber.cs` - `/servo_node/commands` → `EgmClient.SendJoints` (250 Hz)

Drop the `MetaMoveRosBridge` GameObject in your scene (already present in `Scene_Robot.unity`).

### ROS 2 (`ros2/`)

Docker image based on `ros:jazzy-ros-base` with MoveIt 2, RViz, ros2-control, rosbridge suite, and the Unity ROS-TCP endpoint pre-built into `/opt/ros2_extras`.

Launch the full stack:

```bash
cd ros2
docker compose run --rm ros2 \
  ros2 launch /opt/metamove_ws/src/abb_gofa_custom/abb_crb15000_moveit/launch/metamove_servo.launch.py
```

This starts:
- `move_group` with the GoFa SRDF and OMPL planning
- `servo_node` with `servo_crb15000.yaml` (twist + joint + pose command modes)
- `rosbridge_websocket` on `:9090` (for roslibpy clients)
- `ros_tcp_endpoint` on `:10000` (for Unity)
- `rviz2` with MoveIt motion planning

### RAPID (`robotstudio/`)

Two modules cover the controller side:

- **`MetaMoveJointStream.mod`** - bare-minimum continuous joint EGM. `EGMSetupUC` + `EGMActJoint` + `EGMRunJoint` with `MaxSpeedDeviation:=1000` and a long `CondTime`. Drop in via RWS, point the production entry point at `main`, hit play.
- **`MetaMoveCore.mod`** - slightly richer dispatcher with pose-mode and joint-mode case branches. Useful when developing against the StateMachine Add-In v2.0.

`ROB_1_udpuc.cfg` is the SIO configuration that registers the UDPUC device pointing at the Python EGM bridge.

### EGM bridge (`bridge/egm-bridge/`)

The **Python EGM bridge** - this is what drives the real GoFa. It connects ROS to the controller's EGM over UDP and keeps the 250 Hz loop off the headset and off WSL. Two flavors:

- `egm_bridge_identity.py` - receives `EgmRobot`, echoes the current joints back so the EGM session stays alive without moving the robot.
- `egm_bridge_servo.py` - same plus `rosbridge_websocket` client that publishes `/joint_states` and subscribes to `/servo_node/commands`. Useful when running headless without Unity.

`Dockerfile` + `docker-compose.yml` ship a macvlan-networked container so the bridge appears as its own device on the lab LAN - sidesteps WSL2's UDP-receive bug entirely.

---

## Quickstart

Clone the repository (it uses **Git LFS** for the demo videos and deliverables):

```bash
git clone https://github.com/eliasbitsch/MetaMove.git
cd MetaMove
git lfs pull        # fetch large media if git-lfs didn't pull them on clone
```

This assumes the lab network is `192.168.125.0/24` with the GoFa controller at `192.168.125.1` and a workstation reachable on `192.168.125.99`.

This repository is public: credentials stay on your machine, see [docs/local-secrets.md](docs/local-secrets.md).

### 1. ROS stack (Linux / WSL)

```bash
cd ros2
docker compose run --rm ros2 \
  ros2 launch /opt/metamove_ws/src/abb_gofa_custom/abb_crb15000_moveit/launch/metamove_servo.launch.py
```

Wait for `Rosbridge WebSocket server started on port 9090` and `ROS-TCP Server` to come up.

### 2. RAPID side

Load `robotstudio/rapid/MetaMoveJointStream.mod` onto the controller via RWS or the FlexPendant, load `ROB_1_udpuc.cfg`, warm-restart, set program pointer to `main`, motors on, play.

### 3. EGM bridge (Python)

Run the standalone Python bridge on a machine that can reach the controller's EGM UDP (Windows or Linux):

```bash
cd bridge/egm-bridge
python egm_bridge_servo.py --rosbridge-host <ROS_HOST> --port 6511
```

It bridges ROS to the GoFa at 250 Hz: `/servo_node/commands` → EGM/UDP, and `EgmRobot` feedback → `/joint_states`.

### 4. Quest 3 deployment

Switch the build target to Android, build the AR scene as an APK, install on the Quest. The same scripts run there - the headset publishes its hand pose into ROS and the Python EGM bridge on the workstation does the EGM translation. When the headset goes offline the bridge holds the last pose and the robot stops safely.

---

## Hardware

- ABB GoFa CRB 15000-5/0.95 with OmniCore controller running RobotWare 7.20 + the EGM (3124-1) option
- Meta Quest 3 (Quest 2 also works with reduced fidelity)
- Windows 10/11 PC for RobotStudio and the Python EGM bridge
- Optional Linux PC for hosting the Python EGM bridge and ROS in a single box

## Software

- Unity 6 with Meta XR SDK and URDF Importer
- RobotStudio 2024 with the matching RobotWare 7.20 system image
- Docker Desktop or native Docker in WSL2 Ubuntu for the ROS image
- Python 3.12 for the standalone bridges

---

## Status

- EGM joint streaming proven on the real GoFa at 250 Hz with sub-millisecond bridge RTT
- MoveIt Servo end-to-end on real hardware with cartesian, joint, and pose command modes
- Full pipeline demonstrated end-to-end on the real GoFa: Quest 3 -> ROS 2 -> Python EGM bridge -> controller
- Six pick-and-place demo scenarios scoped (chess, stone sort, framing, mug, pins, big stone)

## Team

MetaMove is built by **Elias Bitsch**, **Viktoriia Ovdiienko**, and **Philip Stix**.