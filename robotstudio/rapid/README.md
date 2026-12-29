# RAPID

| File | Use |
|---|---|
| `MetaMoveJointStream.mod` | Used by MetaMove. One loop in joint EGM, routine `MetaJointMain`. |
| `ROB_1_udpuc.cfg` | EGM device `ROB_1`: change the remote address to that of your PC before loading. |

Needs RobotWare 7 with the option *3124-1 Externally Guided Motion*.

`MetaJointMain` drives to the start pose (axis 5 at 90 degrees) with a normal motion at 50 mm/s, then follows the joint
targets of the bridge. Without a partner EGM ends and starts again until the bridge answers.

Load the module into `T_ROB1` and set the program pointer to the **routine** `MetaJointMain`. The routine is not called
`main` because a task may have only one; a second one keeps the whole program from loading (event 40160).

With `\MaxSpeedDeviation:=1000` this module does not limit the speed of the EGM corrections. The limits are in the
trajectory relay, in the command guard of the bridge and in the SafeMove configuration of the cell.
