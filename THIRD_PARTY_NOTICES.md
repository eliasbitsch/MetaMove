# Third-party notices

MetaMove is licensed under the [Apache License 2.0](LICENSE). The files listed here come from others and keep their own
license. The license texts are next to the files.

## In this repository

| Path | What | Origin | License |
|---|---|---|---|
| `ros2/abb_gofa_custom/abb_crb15000_support/` | URDF and meshes of the CRB 15000 | [ros-industrial/abb](https://github.com/ros-industrial/abb) (G.A. vd. Hoorn, Marco Palma) | Apache-2.0 |
| `ros2/abb_gofa_custom/abb_crb15000_moveit/` | MoveIt configuration, changed for MetaMove | Michael Schebek, UAS Technikum Wien | BSD-3-Clause, as declared in its `package.xml` |
| `ros2/abb_ros2/abb_resources/` | Shared URDF materials | [PickNikRobotics/abb_ros2](https://github.com/PickNikRobotics/abb_ros2), ros-industrial (Levi Armstrong, SwRI) | Apache-2.0 |
| `ros2/abb_ros2_msgs/` | ROS 2 messages for EGM and RWS, unchanged | [gbartyzel/abb_ros2_msgs](https://github.com/gbartyzel/abb_ros2_msgs), Copyright (c) 2020 ABB Schweiz AG | BSD-3-Clause |
| `bridge/egm-mock/egm.proto`, and `egm_pb2.py` generated from it | EGM message definition | [ros-industrial/abb_libegm](https://github.com/ros-industrial/abb_libegm), Copyright (c) 2015 ABB Schweiz AG | BSD-3-Clause (`bridge/egm-mock/LICENSE.abb_libegm`) |
| `unity-quest/Assets/MetaMove/Robot/Meshes/rparak_FBX/` | Robot and gripper models for Unity | [rparak/Unity3D_ABB_CRB_15000_GoFa_EGM](https://github.com/rparak/Unity3D_ABB_CRB_15000_GoFa_EGM), Copyright (c) 2023 Roman Parak | MIT |
| `unity-quest/Assets/TextMesh Pro/` | TextMesh Pro resources; font Liberation Sans | Unity Technologies; Liberation Fonts | Unity Companion License; SIL Open Font License 1.1 |
| `docs/diagrams/icons/` meta, unity, docker, ros, linux, abb; also inside `docs/images/*.svg` | Logos, shape unchanged | [Simple Icons](https://github.com/simple-icons/simple-icons) 16.42.0 | CC0-1.0 (`LICENSE.simple-icons`), covers the drawing, not the trademark |
| `docs/diagrams/icons/` python, windows; also inside `docs/images/*.svg` | Logos, shape and colours unchanged, Python without the shadow below it | [Devicon](https://github.com/devicons/devicon) 2.17.0, Copyright (c) 2015 konpa | MIT (`LICENSE.devicon`), covers the drawing, not the trademark |
| `docs/diagrams/icons/` all other icons; also inside `docs/images/*.svg` | Line icons | [Lucide](https://github.com/lucide-icons/lucide) 1.96.0 | ISC, partly MIT from Feather (`LICENSE.lucide`) |

The robot geometry goes back to CAD data published by ABB, the gripper to CAD data published by SCHUNK.
The Linux penguin Tux is by Larry Ewing (lewing@isc.tamu.edu), made with The GIMP.

All names and logos are trademarks of their owners, among them ABB (also GoFa, OmniCore, RobotStudio, RAPID, SafeMove),
Meta (also Meta Quest), Unity, Docker, ROS, Python, Microsoft (Windows) and Linus Torvalds (Linux). They only name the
products MetaMove works with. This project is not affiliated with or endorsed by any of these owners.

## Downloaded when you build

These parts are not in the repository. The Unity Package Manager, pip and apt fetch them, and their own terms apply.

| Part | License |
|---|---|
| Meta XR SDK 207 | Meta Platform Technologies SDK License Agreement |
| Unity packages (XR, URP, Input System and others) | Unity Companion License or the license in the package |
| ROS-TCP-Connector, ROS-TCP-Endpoint, URDF-Importer | Apache-2.0 |
| ROS 2 Jazzy, MoveIt 2, rosbridge | Apache-2.0, BSD-3-Clause |
| protobuf, roslibpy, cbor2, PyYAML, NumPy | BSD-3-Clause, MIT |
| Electron (only `tools/launcher`) | MIT |

The APK of a release contains the Meta XR SDK and the Unity runtime under these terms.

## Linked

`MRE2-GOFA_Dashboard` is a git submodule. It points to a separate repository by Philip Stix that states no license. Its
code is not part of MetaMove and not covered by the license of MetaMove.
