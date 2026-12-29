# End-to-end test

Starts the launch file of the real robot (`metamove_real.launch.py`) and the EGM bridge and tests them against a
simulated controller (`controller_sim.py`, EGM over UDP at 250 Hz) and a simulated headset (`fake_quest.py`, ROS-TCP).

```bash
docker compose -f ros2/docker/docker-compose.yml run --rm -v "$PWD":/repo ros2 bash /repo/ros2/test/e2e/run.sh
```

It opens the ports 9090, 10000 and 6515 inside the container. Never run it next to a live robot.

The test needs about four free CPU cores. On a fully loaded PC the bridge loses packets, the robot holds its pose, and
tests that wait for a motion fail.
