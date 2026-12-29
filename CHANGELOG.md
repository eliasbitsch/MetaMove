# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.1.0] - 2026-12-29

Based on the state that ran on the real GoFa on 25 September 2026. The changes since then are tested against a simulated
controller and headset, not yet on the robot.

### Added

- Ghost preview in MANUAL: the robot moves only after OK.
- End-to-end test of the ROS chain and the EGM bridge without a robot.
- Launcher and start script for Windows, robot console, reason for a standstill in headset and console.
- License, third-party notices, contribution guide, CI.

### Changed

- Unity 6000.3.27f2, Meta XR SDK 207.0.1.
- Speed scaling from 1.1 m to 2.5 m (was 0.6 m to 2.0 m), stop 0.5 s after the last distance (was 1.5 s).
- The controller login has no built-in default. The ROS address in the app is `127.0.0.1` until you set one.
- Documentation rewritten, diagrams as SVG.

### Fixed

- The path could start without a start command as soon as a headset sent a distance.
- The PC stop called a service that did not exist, so the current motion ran to its end.
- After the loss of EGM the bridge kept publishing the last joint state as if it were new.
- One unanswered request to MoveIt blocked hand control until a restart.
- The bridge did not accept the controller again after it changed its UDP port.
- On Windows the bridge ended with an error when the controller closed its EGM port.
- A new start command did not cancel a pending drive home.
- The virtual robot could jump when the marker was measured badly for a moment.
- The container did not start from a Windows checkout with CRLF line ends.
- Every APK contained an access token and the network address of the PC that built it.

### Removed

- bHaptics SDK (its license does not allow redistribution), Unity and Meta sample files. The haptics adapters stay and
  compile when you import the SDK yourself.
- Earlier trials: RAPID dispatcher, RWS node, Gazebo configuration, unused ROS nodes and consoles, 50 Unity scripts that
  no scene used (panels, gestures, overlays).

## [lab-2026-09-26]

State of the tests on the real robot on 25 September 2026.

## [submission-2026-07-03]

Submission of the master's course project.

[1.1.0]: https://github.com/eliasbitsch/MetaMove/releases/tag/v1.1.0
[lab-2026-09-26]: https://github.com/eliasbitsch/MetaMove/tree/lab-2026-09-26
[submission-2026-07-03]: https://github.com/eliasbitsch/MetaMove/tree/submission-2026-07-03
