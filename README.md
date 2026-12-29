# MetaMove

Control an **ABB GoFa CRB 15000** with your bare hands from a **Meta Quest 3**. You see the real robot through
passthrough, drag a ghost copy of it to where it should go, press OK, and the robot follows. When it works on its own
along a taught path, it slows down as you walk up and stops before you reach it.

[![CI](https://github.com/eliasbitsch/MetaMove/actions/workflows/ci.yml/badge.svg)](https://github.com/eliasbitsch/MetaMove/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-0f766e)](LICENSE)

![A person with a Quest 3 walks up to the GoFa and the robot stops, then walks away and it continues (2.5x speed)](docs/images/speed-scaling.webp)

<sub>Real robot, June 2026, 2.5x speed. [Full video](docs/images/demo.mp4)</sub>

> [!WARNING]
> Research software. The distance-based speed scaling is **not** a certified safety function and does not replace a risk
> assessment, SafeMove or an emergency stop. Try every change on a RobotStudio Virtual Controller or in the simulation first.
>
> **Known issue in 1.1.0:** if `distance_speed_scaler` hangs, the robot keeps moving at the last speed. After a crash of
> that node it took almost 4 s in simulation until the arm stood still. Do not run AUTO near people until this is fixed.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/architecture-dark.svg">
  <img alt="Quest 3 app, ROS 2 in Docker, EGM bridge and OmniCore controller, with the protocol and rate of every link" src="docs/images/architecture-light.svg">
</picture>

- **The controller runs one RAPID loop** in joint EGM. Planning, inverse kinematics and collision checks happen in
  MoveIt 2, so there is no switching between EGM modes.
- **The 250 Hz loop stays small.** A Python process next to ROS talks EGM to the controller. It drops commands that
  jump, that are stale, or that arrive while the motors are off, and holds the measured pose instead.
- **Speed changes in the middle of a motion.** The relay replays a trajectory along its time axis; the distance only
  changes how fast that time runs.

### Two modes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/modes-dark.svg">
  <img alt="AUTO drives the taught path after a start command, MANUAL moves the robot only after OK" src="docs/images/modes-light.svg">
</picture>

### Speed and distance

The distance runs from the headset to the robot base. The system does not see hands, the reach of the arm or people
without the headset.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/speed-scaling-dark.svg">
  <img alt="The speed is zero up to 1.1 m, rises linearly and reaches the set limit at 2.5 m" src="docs/images/speed-scaling-light.svg">
</picture>

## Try it without a robot

Needs Docker with Compose v2, on Linux or in WSL2. The first start builds the ROS workspace and takes a few minutes.

```bash
git clone https://github.com/eliasbitsch/MetaMove.git
cd MetaMove
docker compose -f ros2/docker/docker-compose.yml build
docker compose -f ros2/docker/docker-compose.yml run --rm --name metamove ros2 \
  ros2 launch metamove_bridge metamove_sim_playback.launch.py
```

A simulated GoFa now drives the taught path. Watch it from a second terminal:

```bash
docker exec metamove /entrypoint.sh ros2 topic echo /joint_states --field position
```

Distance scaling, the headset app and the real robot: [Getting started](docs/getting-started.md).

## What has been tested where

| | Simulation | Real GoFa |
|---|---|---|
| AUTO: path, speed scaling, stop when the headset comes off, home | yes | yes, 25 September 2026 |
| Command guard and TCP speed cap | yes | yes, 25 September 2026 |
| MANUAL: ghost preview and OK | yes | not yet |
| Meta XR SDK 207 (30 October 2026) and the fixes in 1.1.0 | yes | not yet |

The state that ran on the robot in September is tagged [`lab-2026-09-26`](https://github.com/eliasbitsch/MetaMove/tree/lab-2026-09-26).
"Simulation" means the [end-to-end test](ros2/test/e2e/): the real ROS launch file and EGM bridge against a simulated
controller and a simulated headset.

## Requirements

| | |
|---|---|
| Robot | ABB GoFa CRB 15000-5/0.95, OmniCore, RobotWare 7.20 with the EGM option (3124-1) |
| Headset | Meta Quest 3 in developer mode |
| PC | Windows 11 with WSL2, or Linux; a wired port for the robot network |
| Software | Docker, Python 3.12, Unity 6000.3.27f2 (only to build the headset app) |

## Repository

| Path | Contents |
|---|---|
| [`unity-quest/`](unity-quest/) | Headset app (Unity 6, Meta XR SDK) |
| [`ros2/docker/metamove_bridge/`](ros2/docker/metamove_bridge/) | ROS 2 nodes, launch files, parameters |
| [`ros2/abb_gofa_custom/`](ros2/abb_gofa_custom/) | URDF and MoveIt configuration of the GoFa |
| [`bridge/`](bridge/) | EGM bridge, operator consoles, EGM mock |
| [`robotstudio/rapid/`](robotstudio/rapid/) | RAPID module and EGM device configuration |
| [`tools/`](tools/) | Start script and launcher for Windows, teaching, robot console |
| [`docs/`](docs/) | Manual, also as [PDF](MetaMove-Technical-Documentation.pdf) |

The web dashboard is a separate project by Philip Stix, linked as the submodule
[MRE2-GOFA_Dashboard](https://github.com/philip-stack/MRE2-GOFA_Dashboard). MetaMove runs without it.

## Contributing

Issues and pull requests are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md). Please report security problems as
described in [SECURITY.md](SECURITY.md). Changes are listed in the [changelog](CHANGELOG.md).

## Team and citation

MetaMove was built by Elias Bitsch, Viktoriia Ovdiienko and Philip Stix, with Alexandra Saliger, Nikolaus Angel and
Horst Orsolits, at the University of Applied Sciences Technikum Wien. It started as a master's course project in 2026.

> E. Bitsch, V. Ovdiienko, P. Stix, A. Saliger, N. Angel, and H. Orsolits, "MetaMove: Bare-Hand Mixed-Reality
> Teleoperation of a Collaborative Robot with a Distance-Based Speed-Scaling Safety Layer," in *2026 IEEE International
> Symposium on Mixed and Augmented Reality Adjunct (ISMAR-Adjunct), XR-SPro Workshop*, 2026.

GitHub's "Cite this repository" uses [CITATION.cff](CITATION.cff).

## License

[Apache License 2.0](LICENSE). Parts by others keep their own licenses, listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
