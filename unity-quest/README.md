# Headset app

Unity 6000.3.27f2 with the Meta XR SDK 207. Building and installing: [Getting started](../docs/getting-started.md).

| Scene in `Assets/MetaMove/Scenes` | Use |
|---|---|
| `Scene_Robot` | The app: ROS connection, ghost robot, speed scaling, buttons |
| `PaperDemo` | Offline demo without ROS and marker, *MetaMove > Build Paper Demo APK* |
| `Scene_QRTest` | Marker tracking and spatial anchor |
| `VisualIK`, `Playground/PinchDragGoFa`, `Hud` | Trials for inverse kinematics, grabbing and the display |

The menu items under *MetaMove* that create or change scenes were used to build them. Some copy parts from the Meta
Interaction SDK samples, which are not in this repository: import them through the Package Manager first.

The haptic vest support compiles only with the bHaptics SDK2 imported and the scripting symbol `METAMOVE_BHAPTICS` set.
