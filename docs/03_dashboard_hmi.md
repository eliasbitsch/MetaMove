# Dashboard and HMI

**Author: Philip Stix**

The robot can be watched and controlled from three places. All of them use the same ROS topics, so they always show the
same state.

## In the headset

| Element | Use |
|---|---|
| Speed display | Distance, current speed, reason when the robot stands still |
| *Automatik* / *Manuell* | Mode switch. *Automatik* drives home and starts the taught path |
| *Home* | Drives to the home position |
| Speed - / + | Speed limit in steps of 10 % |
| *OK* / *Reset* | Confirm or discard the ghost pose in MANUAL |
| Work area | Shows the allowed box for the tool |

The buttons are pressed with the index finger. `robot_status` collects the reasons for a standstill in one place
(`/robot/status`), for example "motors off", "too close" or "no headset distance", together with what to do next.


## On the PC

`tools/robot-console/robot_console.py` is a small window with start, stop, home, speed limit and the state of robot and
controller. It has a test mode in which the distance is ignored; closing the window stops the path and switches the
distance back on.

`tools/launcher` is a window for Windows that starts ROS and the bridge with `tools/metamove_up.ps1` and shows what is
missing.

## Web dashboard

The web dashboard is a separate project by Philip Stix:
[MRE2-GOFA_Dashboard](https://github.com/philip-stack/MRE2-GOFA_Dashboard). It is linked as a submodule and has its own
terms. MetaMove runs without it.

It is a FastAPI application with a web page for monitoring (joint states, tool position, history) and one for tablets. It
joins the ROS network through `rclpy` and reads `/joint_states`, `/tf` and `/diagnostics`. Jogging works with a
heartbeat: the robot moves only as long as the browser keeps sending. `deploy/dashboard/` contains a container for it.
