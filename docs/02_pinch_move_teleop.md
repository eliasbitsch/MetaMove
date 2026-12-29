# Hand Control

**Author: Viktoriia Ovdiienko**

In MANUAL the operator moves the robot with one hand: pinch the handle at the flange, drag, let go, confirm. The robot
does not follow the hand directly. A ghost robot shows the result first.

## What happens

1. **Drag.** The handle sits at the flange. While it is pinched, the headset publishes its pose on
   `/metamove/preview_target`. Only the motion of the handle counts, not where it was grabbed.
2. **Ghost.** `preview_confirm` limits the target to the allowed box, solves the inverse kinematics with MoveIt and sends
   the joint angles back on `/metamove/preview_joints`. A translucent robot in the headset takes this pose.
3. **OK or Reset.** *OK* plans a straight line from the real tool pose to the ghost and checks every point against the
   box and for jumps in the joints. Only if the whole line passes, the robot drives it. Otherwise the headset shows the
   reason and nothing moves. *Reset* discards the ghost.

The motion runs at the set speed limit and below the tool speed limit. The distance does not slow it down, because the
operator stands at the robot in this mode. It stops when the headset comes off.

```{note}
Preview and confirmation are tested in the simulation, not yet on the real robot. The September tests in the lab used
the direct way described below.
```

## Coordinates

Unity is left-handed with Y up, ROS is right-handed with Z up. The headset converts every pose into the base frame of the
robot (`base_link`) before it is sent. The base frame comes from the printed marker at the robot, see
{doc}`getting-started`. Joint angles in Unity and ROS have the same signs; `tools/axis-check` compares both models.

## The ghost and the real robot

The headset shows the measured pose, not the commanded one. `joint_feedback_relay` passes the joint angles from the
controller on to `/robot/joint_feedback`, and the model in the headset follows them. It does not matter who moves the
robot.

## The direct way

`moveit_ik_relay` follows `/metamove/ik_target` without a confirmation. Each cycle it solves the inverse kinematics from
the measured pose, limits every joint to `max_joint_speed` and publishes the result. It does nothing when

- the target is older than `target_timeout`,
- the robot state is older than `joint_state_timeout`,
- the next step would leave the allowed box.

| Parameter | Value | Meaning |
|---|---|---|
| `target_timeout` | 0.3 s | Maximum age of the target |
| `joint_state_timeout` | 0.5 s | Maximum age of the robot state |
| `max_joint_speed` | 0.15 rad/s | Limit per joint |
| `safety_box_min`, `safety_box_max` | see `robot_profile.yaml` | Allowed box for the tool, in `base_link` |

The box belongs to the lab of the authors. Teach your own with `tools/teach-box/teach_box.py`.

A third way runs through MoveIt Servo: `pose_to_twist_node` turns a target pose into velocities, started with
`metamove_servo.launch.py` in `abb_crb15000_moveit`. It is not part of the tests.

## Files

| File | Job |
|---|---|
| `Scripts/Interaction/PhantomGrabRelay.cs` | Hand to target: the target follows the pinching hand, at most 0.5 m from the start |
| `Scripts/Robot/Ros/IKTargetPosePublisher.cs` | Converts and publishes the target |
| `Scripts/Robot/Ros/GhostPreview.cs` | Ghost robot |
| `Scripts/Robot/Ros/PreviewCommandButton.cs` | OK and Reset |
| `metamove_bridge/preview_confirm.py` | Inverse kinematics; line check and execution after OK |
| `metamove_bridge/moveit_ik_relay.py` | Direct way |
| `metamove_bridge/joint_feedback_relay.py` | Measured pose for the headset |
