# ROS 2 side

ROS 2 Jazzy with MoveIt 2, rosbridge and the ROS-TCP endpoint in one Docker image. The sources are mounted from the
repository and built on the first start. How to run it: [Getting started](../../docs/getting-started.md).

| Compose service | Use |
|---|---|
| `ros2` | Shell, simulation, development |
| `robot` | Everything for the real robot (`metamove_real.launch.py`), restarts by itself |
| `rviz` | RViz in the same ROS domain |

`ros2` and `robot` use the same ports, so run one of them at a time.

| Launch file in `metamove_bridge` | Starts |
|---|---|
| `metamove_real.launch.py` | All nodes for the real robot, with `config/robot_profile.yaml` |
| `metamove_sim_playback.launch.py` | Taught path with a simulated robot |
| `metamove_sim_ik.launch.py` | Direct hand control with a simulated robot |
| `metamove_rviz.launch.py` | RViz |

| Node | Job |
|---|---|
| `distance_speed_scaler` | Distance to speed, modes, stop when the headset is gone |
| `jtc_servo_relay` | Takes trajectories from MoveIt and plays them at the current speed |
| `dpp_playback` | Plans and repeats the taught path |
| `preview_confirm` | Ghost robot and motion after OK |
| `moveit_ik_relay` | Direct hand control |
| `joint_feedback_relay` | Measured pose for the headset |
| `robot_status` | One reason for "why does it not move" |
| `dpp_teach`, `pose_to_twist_node`, `fake_joint_state_publisher` | Teaching, MoveIt Servo, simulated robot |

## Development

Python changes take effect after a restart of the node. After changes in packages or launch files:

```bash
docker exec -it metamove bash -c "source /opt/ros/jazzy/setup.bash && cd /opt/metamove_ws && colcon build --symlink-install"
```

Unit tests: `pytest ros2/docker/metamove_bridge/test`. Whole chain: [`ros2/test/e2e`](../test/e2e/).
