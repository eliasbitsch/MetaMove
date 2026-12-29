# Distance-Based Speed Scaling

**Author: Elias Bitsch**

The closer the person with the headset is, the slower the robot moves along its path. The scaling works in AUTO.

```{warning}
The distance runs from the head of the person wearing the headset to the base of the robot. The system does not see hands
in front of the head, the reach of the arm or other people.
```

```{note}
In MANUAL the operator stands next to the robot on purpose. A confirmed motion runs at the set speed limit, independent of
the distance. It stops when the headset comes off, and the tool speed limit applies.
```

![The speed is zero up to 1.1 m, rises linearly and reaches the set limit at 2.5 m](images/speed-scaling-light.svg)

Two properties matter:

- **It slows down at once and speeds up slowly.** A lower value is applied in the next cycle, a higher one is ramped.
- **No signal means stop.** When the headset comes off or the connection drops, the robot stops.

## The rule

The headset measures the distance `d` from the head to the robot base and publishes it on `/quest/min_distance`.
`distance_speed_scaler` turns it into a factor between 0 and 1:

```text
d <= d_near           factor = 0
d_near < d < d_far    factor = (d - d_near) / (d_far - d_near)
d >= d_far            factor = 1
```

The factor is multiplied by the speed limit the operator has set (`max_speed`). The distance passes a low-pass filter
first, but the stop does not wait for the filter: a raw distance at or below `d_near` sets the factor to 0 directly.

## How it reaches the robot

1. `distance_speed_scaler` writes the result into the parameter `live_speed` of the trajectory relay
   (`jtc_servo_relay`, node name `joint_trajectory_controller`).
2. The relay runs at 50 Hz. In each cycle it advances the time cursor of the current trajectory by `period * live_speed`
   and publishes the interpolated joint positions on `/servo_node/commands`.
3. The EGM bridge passes them on at 250 Hz.

A `live_speed` of 0 stops the robot in the middle of a motion. When the value rises again, the motion continues on the
same path.

When no distance arrived for `stale_timeout`, the scaler sets the speed to 0 and pauses the path playback. When the
headset is back, a path that was running before continues. It never starts a path by itself: the first motion always
needs a start command.

Independent of the distance, the relay limits the speed of the tool centre point to `max_tcp_speed`. The value lies below
the SafeMove tool speed limit of the lab cell, measured on the robot: 406 mm/s ran clean, 541 mm/s tripped.

## Parameters

Values for the real robot from `ros2/docker/metamove_bridge/config/robot_profile.yaml`.

| Node | Parameter | Value | Meaning |
|---|---|---|---|
| `distance_speed_scaler` | `d_near` | 1.1 m | The robot stands still at this distance and below |
| | `d_far` | 2.5 m | Full set speed from here on |
| | `max_speed` | 0.5 | Speed limit at the start, changed from headset or console |
| | `stale_timeout` | 0.5 s | No distance for this long means stop |
| | `ema_alpha` | 0.3 | Low-pass filter, higher reacts faster |
| | `up_rate` | 0.6 /s | Fastest rise of the factor |
| | `distance_override` | false | PC test mode: ignores the distance |
| `joint_trajectory_controller` | `time_scale` | 1.5 | Trajectories run 1.5 times slower than planned |
| | `max_tcp_speed` | 0.38 m/s | Limit for the tool centre point |

The distances are chosen for the lab: a workbench keeps people about one metre away from the robot. They are not derived
from a stopping-distance calculation. Measure and set your own.

## Files

| File | Job |
|---|---|
| `Scripts/Safety/SafetyHud.cs` | Measures and publishes the distance, shows the current speed |
| `Scripts/Safety/MaxSpeedControl.cs` | Buttons for the speed limit |
| `Scripts/Safety/ScalingModeToggle.cs` | Switch between AUTO and MANUAL, start command |
| `Scripts/Safety/ProximitySpeedController.cs` | The same rule without ROS, for the offline demo |
| `metamove_bridge/distance_speed_scaler.py` | Scaling, stop on a missing signal, modes |
| `metamove_bridge/jtc_servo_relay.py` | Trajectory relay with time cursor and tool speed limit |
