# Contributing

Issues, questions and pull requests are welcome. For larger changes open an issue first.

## Safety comes first

This code moves a real robot. For changes to speed, distances, stop behaviour, the command guard or EGM:

- describe what happens when a signal is missing, late or wrong,
- add a test that fails without the change,
- say where you ran it: simulation, RobotStudio Virtual Controller or real robot. "Not tested on a robot" is a fine
  answer, silence is not.

## Tests

```bash
pip install pytest numpy pyyaml protobuf roslibpy
pytest ros2/docker/metamove_bridge/test bridge/egm-bridge
```

The CI runs these tests, builds the documentation and scans for credentials. Please run the
[end-to-end test](ros2/test/e2e/) for changes to ROS nodes or the bridge, and build the Unity project when you change it;
the CI has no Unity license.

## Conventions

- Code, comments and documentation are in English.
- Tunable numbers of the real robot belong in `ros2/docker/metamove_bridge/config/robot_profile.yaml`, with the reason.
- No credentials, addresses of your network or controller backups. `sh tools/check-secrets.sh --install` adds a git hook
  that checks this. See [docs/local-secrets.md](docs/local-secrets.md).
- For files from other projects add origin and license to [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Contributions are licensed under the [Apache License 2.0](LICENSE).
