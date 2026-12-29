# egm-bridge

`egm_bridge_servo.py` receives the state of the robot over EGM (UDP, 250 Hz), publishes `/joint_states` at 50 Hz, and
sends the latest joint command from `/servo_node/commands` back to the controller. It talks to ROS through rosbridge.

```bash
pip install protobuf roslibpy
python egm_bridge_servo.py --host 192.168.125.100 --port 6515 -v
```

| Option | Default | Meaning |
|---|---|---|
| `--host` | `0.0.0.0` | Local address. On a PC with several network ports set it to the remote address of the controller's EGM device; the controller ignores answers from any other address. |
| `--port` | `6515` | UDP port, same as in the EGM device |
| `--rosbridge-host`, `--rosbridge-port` | `127.0.0.1`, `9090` | Where ROS runs |
| `--robot-ip` | first sender | Accept EGM packets only from this address |
| `--arm-tol-deg` | `2` | The guard passes commands only after one was this close to the measured pose |
| `--jump-tol-deg` | `15` | A command further away trips the guard |

## The command guard

`command_guard.py` decides on every cycle whether a command may reach the robot. Commands pass only while RAPID runs and
the motors are on. After a stop, a jump or a lost connection the bridge holds the measured pose until a new command
starts close to it. Without this, a trajectory that kept running in ROS during a stop would make the arm jump at the
next Play. Tests: `pytest test_command_guard.py`.

## Tools

| File | Use |
|---|---|
| `egm_bridge_identity.py` | Echo the measured pose. Checks network and EGM device, the robot stays still. |
| `rescue_jog.py` | Move one axis by a few degrees when the arm is stuck. Skips the speed scaling, at most 20 degrees per call. |
| `rws2_loadmod.py` | Load a RAPID module from the controller's HOME folder over RWS 2.0 |
| `activate_servo.py`, `teleop_console.py` | Keyboard control through MoveIt Servo (`metamove_servo.launch.py`), an older alternative to the headset path |

Start, stop, home and speed are in [`tools/robot-console`](../../tools/robot-console/).
