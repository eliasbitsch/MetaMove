# MetaMove - Technical Documentation

MetaMove controls an **ABB GoFa CRB 15000** with bare hands from a **Meta Quest 3**. The operator sees the real robot
through passthrough, drags a ghost copy of it to the target and confirms. When the robot works along a taught path, its
speed depends on how close the person with the headset is.

```{warning}
Research software. The distance-based speed scaling is not a certified safety function and does not replace a risk
assessment, SafeMove or an emergency stop.
```

![Quest 3, workbench and the GoFa CRB 15000 in the lab](images/setup.png)

## System overview

![Quest 3 app, ROS 2 in Docker, EGM bridge and OmniCore controller](images/architecture-light.svg)

| Part | Runs on | Job |
|---|---|---|
| Headset app | Meta Quest 3 | Hands, ghost robot, buttons; measures the distance and sends it 20 times per second |
| ROS 2 Jazzy | Docker (Linux or WSL2) | Planning, inverse kinematics, collision check, speed scaling, trajectory relay |
| EGM bridge | the same PC, outside Docker | Exchanges joint positions with the controller at 250 Hz, checks every command |
| RAPID module | OmniCore controller | One loop in joint EGM |

There are three decisions behind this split:

- **One RAPID loop.** The controller only follows joint targets. No switching between EGM modes, no motion logic on the
  controller.
- **A small real-time part.** Only the bridge has to keep up with 250 Hz. When ROS stops or the network drops, the bridge
  holds the measured pose.
- **Speed is applied to time, not to positions.** The relay moves through a planned trajectory more slowly or stops in it.
  The path in space stays the planned one.

## Two modes

![AUTO drives the taught path after a start command, MANUAL moves the robot only after OK](images/modes-light.svg)

**AUTO** repeats a taught path after a start command, and the distance sets the speed. **MANUAL** moves the robot to the
pose of the ghost after the operator pressed *OK*, at the set speed limit. In both modes the robot stops when the headset
comes off.

## Repository

| Path | Contents |
|---|---|
| `unity-quest/` | Headset app (Unity 6, Meta XR SDK) |
| `ros2/docker/metamove_bridge/` | ROS 2 nodes, launch files, parameters |
| `ros2/abb_gofa_custom/` | URDF and MoveIt configuration of the GoFa |
| `bridge/` | EGM bridge, operator tools, EGM mock |
| `robotstudio/rapid/` | RAPID module and EGM device configuration |
| `tools/` | Start script and launcher for Windows, teaching, robot console |

## Team

MetaMove started as a master's course project at the University of Applied Sciences Technikum Wien in 2026. The three
subsystems were led by:

- **Elias Bitsch** - distance-based speed scaling ({doc}`01_distance_speed_scaling`)
- **Viktoriia Ovdiienko** - inverse kinematics with hand control ({doc}`02_pinch_move_teleop`)
- **Philip Stix** - dashboard and HMI ({doc}`03_dashboard_hmi`)

```{toctree}
:maxdepth: 2
:caption: Contents

getting-started
01_distance_speed_scaling
02_pinch_move_teleop
03_dashboard_hmi
reference
local-secrets
```
