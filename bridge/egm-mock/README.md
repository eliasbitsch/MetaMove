# egm-mock

- `egm.proto`: message definition of ABB's Externally Guided Motion, from
  [abb_libegm](https://github.com/ros-industrial/abb_libegm) (BSD-3-Clause, see `LICENSE.abb_libegm`)
- `egm_pb2.py`: generated from it, used by the bridge
- `egm_mock.py`: answers `EgmSensor` packets with a robot that reaches every joint target at once. For developing an EGM
  client; it has no dynamics. For those use a RobotStudio Virtual Controller.

```bash
pip install protobuf
python egm_mock.py --port 6511 -v
```

The [end-to-end test](../../ros2/test/e2e/) has its own simulated controller, which sends the robot state at 250 Hz the
way an OmniCore does.
