# Reference

## Links

What the arrows in the system overview carry.

| Link | Protocol, port | Towards the robot | Back |
|---|---|---|---|
| Headset - ROS | ROS-TCP, TCP 10000 | Distance 20 Hz; ghost pose, OK, start, home, mode, speed limit | Joint angles 50 Hz; speed factor, status and reason 4 Hz |
| ROS - EGM bridge | rosbridge, WebSocket 9090 | Joint targets 50 Hz | Joint states 50 Hz, bridge status 5 Hz |
| EGM bridge - controller | EGM (protobuf), UDP 6515 | Joint targets in degrees, 250 Hz | Measured joints, RAPID and motor state, 250 Hz |

## Parts

| Part | Name in the code | Job and limits |
|---|---|---|
| AUTO path | `dpp_playback` | Drives home after the start command, then repeats the taught path |
| MANUAL move | `preview_confirm` | Shows the ghost, checks IK and working area, moves in a straight line only after OK, then holds |
| MoveIt 2 | `move_group` | Plans the path, solves inverse kinematics, checks for collisions |
| Speed scaling | `distance_speed_scaler` | Speed 0 up to 1.1 m, full from 2.5 m, writes `live_speed` (0 to 1); stops when no distance came for 0.5 s |
| Trajectory relay | `jtc_servo_relay` | Plays the trajectory at `live_speed`, tool at most 0.38 m/s |
| Command guard | `command_guard.py` | Blocks jumps, wrong or missing values, and commands while RAPID or the motors are off |
| Hold pose | `egm_bridge_servo.py` | Without a fresh command the bridge sends the measured pose back |
| RAPID loop | `MetaMoveJointStream.mod` | One loop in joint EGM (`EGMActJoint`, `EGMRunJoint`, 4 ms) on RobotWare 7.20 |
| SafeMove | on the controller | Works independently of MetaMove |

## Topics

| Topic | Type | From - to | Meaning |
|---|---|---|---|
| `/quest/min_distance` | `std_msgs/Float32` | headset - ROS | Distance from the headset to the robot base in metres, 20 Hz |
| `/quest/scaling_enabled` | `std_msgs/Bool` | headset - ROS | true = AUTO, false = MANUAL |
| `/quest/start_path` | `std_msgs/Bool` | headset - ROS | Start the taught path |
| `/quest/go_home` | `std_msgs/Bool` | headset - ROS | Drive home |
| `/quest/max_speed` | `std_msgs/Float32` | headset, console - ROS | Requested speed limit, 0 to 1 |
| `/robot/max_speed` | `std_msgs/Float32` | ROS - headset, console | Speed limit in use |
| `/robot/speed_factor` | `std_msgs/Float32` | ROS - headset, console | Factor applied right now, 0 to 1 |
| `/robot/status` | `std_msgs/String` | ROS - headset, console | JSON: moving or not, reason, what to do next |
| `/robot/scaler_state` | `std_msgs/String` | ROS | State of the speed scaler |
| `/robot/safety_box` | `std_msgs/Float64MultiArray` | ROS - headset | Allowed box for the tool in MANUAL |
| `/robot/joint_feedback` | `std_msgs/Float64MultiArray` | ROS - headset | Measured joint angles in rad |
| `/metamove/preview_target` | `geometry_msgs/PoseStamped` | headset - ROS | Pose of the ghost |
| `/metamove/preview_joints` | `std_msgs/Float64MultiArray` | ROS - headset | Joint angles of the ghost |
| `/metamove/preview_cmd` | `std_msgs/String` | headset - ROS | `confirm` or `reset` |
| `/metamove/preview_state` | `std_msgs/String` | ROS - headset | State of preview and execution |
| `/metamove/ik_target` | `geometry_msgs/PoseStamped` | headset - ROS | Target for direct control |
| `/joint_states` | `sensor_msgs/JointState` | bridge - ROS | Measured robot state, 50 Hz |
| `/servo_node/commands` | `std_msgs/Float64MultiArray` | ROS - bridge | Joint targets in rad, 50 Hz |
| `/egm/status` | `std_msgs/String` | bridge - ROS | JSON: RAPID, motors, guard, packet rate, 5 Hz |
| `/dpp/state`, `/dpp/wp_index` | `std_msgs/String`, `std_msgs/Int32` | ROS | State of the path playback |

## Services

All of type `std_srvs/Trigger`.

| Service | Effect |
|---|---|
| `/dpp_playback/start` | Drive home, then run the path |
| `/dpp_playback/pause`, `/dpp_playback/resume` | Hold and continue. `resume` is refused before the first start |
| `/dpp_playback/stop` | End the path |
| `/dpp_playback/home` | Drive home |
| `/jtc_relay/stop_now` | Drop the current trajectory at once |

## Parameters

The values for the real robot are in `ros2/docker/metamove_bridge/config/robot_profile.yaml`, each with the reason for
it. The chapters {doc}`01_distance_speed_scaling` and {doc}`02_pinch_move_teleop` explain them.

## Ports

| Port | Protocol | Use |
|---|---|---|
| 6515 | UDP | EGM between controller and bridge |
| 9090 | WebSocket | rosbridge for the EGM bridge, console and tools |
| 10000 | TCP | ROS-TCP endpoint for the headset, one connection at a time |
| 443 | HTTPS | Robot Web Services of the controller |
| 8765 | WebSocket | Foxglove, optional |

None of the ROS ports has a login. Run the system in a separate network.

## Terms

EGM
: Externally Guided Motion. ABB's interface for moving the robot from outside, over UDP at 250 Hz.

RWS
: Robot Web Services. HTTP interface of the controller.

UDPUC
: UDP unicast device in the controller configuration. EGM uses it to know its partner.

TCP
: Tool centre point in robotics, Transmission Control Protocol in networks. This documentation writes "tool" for the first.

SafeMove
: ABB's certified safety supervision in the controller. It works independently of MetaMove.
