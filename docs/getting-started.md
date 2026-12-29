# Getting started

Three steps, each useful on its own: the simulation, the headset app, the real robot.

```{warning}
The robot moves under external control. Try every change in the simulation or on a RobotStudio Virtual Controller first,
and stay within reach of an emergency stop. The speed scaling is not a certified safety function.
```

## 1. Simulation

Needs Docker with Compose v2, on Linux or in WSL2 (Docker Engine inside WSL2, not Docker Desktop). No robot, no headset.

```bash
git clone https://github.com/eliasbitsch/MetaMove.git
cd MetaMove
docker compose -f ros2/docker/docker-compose.yml build
docker compose -f ros2/docker/docker-compose.yml run --rm --name metamove --service-ports ros2 \
  ros2 launch metamove_bridge metamove_sim_playback.launch.py
```

The first start builds the workspace into Docker volumes; later starts take seconds. The launch file brings up MoveIt,
the trajectory relay, rosbridge (port 9090), the ROS-TCP endpoint (port 10000), a simulated robot and the path playback.

Add the speed scaling in a second terminal, and play the approaching person in a third:

```bash
docker exec -it metamove /entrypoint.sh ros2 run metamove_bridge distance_speed_scaler --ros-args -p max_speed:=1.0
```

```bash
docker exec -it metamove /entrypoint.sh ros2 topic pub -r 20 /quest/min_distance std_msgs/msg/Float32 '{data: 3.0}'
```

At `3.0` the robot drives, at `1.8` it drives at half speed, at `0.9` it stands still. Stop publishing and it stops
within a second. The applied factor is on `/robot/speed_factor`.

After an update of the repository, rebuild inside the container with
`colcon build --symlink-install`, or start from scratch by deleting the volumes `metamove-ros2_metamove_*`.

## 2. Headset app

### Install the APK

Download `MetaMoveLab-<version>.apk` from the [releases](https://github.com/eliasbitsch/MetaMove/releases) and compare
the checksum. The headset must be in developer mode.

```bash
adb install -r MetaMoveLab-1.1.0.apk
```

### Or build it

Open `unity-quest/` with Unity **6000.3.27f2** (Android module). Menu *MetaMove > Build Lab APK*, or without the editor:

```powershell
& "C:\Program Files\Unity\Hub\Editor\6000.3.27f2\Editor\Unity.exe" -batchmode -projectPath unity-quest `
  -buildTarget Android -executeMethod MetaMove.EditorTools.LabBuild.BuildOnly -logFile build.log
```

The APK lands in `unity-quest/Builds/MetaMoveLab.apk`. The scene is `Assets/MetaMove/Scenes/Scene_Robot.unity`.

### Tell the app where ROS runs

Without a setting the app uses `127.0.0.1:10000`. That works over USB:

```bash
adb reverse tcp:10000 tcp:10000
```

For Wi-Fi, put the address of the ROS computer into a file on the headset (start the app once before, so that the
folder exists):

```bash
echo "<address of the ROS computer>:10000" > ros_ip.txt
adb push ros_ip.txt /sdcard/Android/data/com.MetaMove.Lab/files/ros_ip.txt
```

Only one headset can be connected to the ROS-TCP endpoint at a time.

### Place the robot

Print `docs/markers/METAMOVE_ROBOT_BASE_01_print.pdf` at 100 % and put it at the robot base as shown on the sheet. The
app finds the marker, places the virtual robot and keeps it with a spatial anchor.

## 3. Real robot

### Network

Connect a wired port of the PC to the robot and give it a fixed address in the robot network. The examples use the ABB
defaults for the service port: controller `192.168.125.1`, PC `192.168.125.100`. Allow incoming UDP on port 6515 in the
firewall.

### Controller

1. Load `robotstudio/rapid/MetaMoveJointStream.mod` into `T_ROB1`.
2. Set up the EGM device (Communication, UDP Unicast Device), or load `robotstudio/rapid/ROB_1_udpuc.cfg` after changing
   the address, then restart the controller:

   | Name | Type | Remote address | Remote port | Local port |
   |---|---|---|---|---|
   | `ROB_1` | UDPUC | `192.168.125.100` | 6515 | 6515 |

3. Set the program pointer to the routine **`MetaJointMain`**. *PP to Main* is wrong: `T_ROB1` has its own `main`, and a
   second one would stop the whole program from loading (event 40160).

The controller drops EGM packets that do not come from the configured remote address. If the robot ignores commands,
check this first.

### Login for the tools

The scripts in `tools/` read the state of the controller over Robot Web Services. Copy `secrets.example.env` to
`secrets.local.env` and enter the login of your controller. The file is ignored by git.

### Start on Windows

```powershell
pip install protobuf roslibpy pyyaml
powershell -ExecutionPolicy Bypass -File tools\metamove_up.ps1
```

The script checks network, firewall, controller and program pointer, starts ROS in WSL2 and the EGM bridge, connects a
headset on USB, and says what is missing. `-RobotIp`, `-PcIp`, `-EgmPort` and `-RosIp` change the addresses. The
launcher in `tools/launcher` puts a window on top of it.

### Start by hand

```bash
docker compose -f ros2/docker/docker-compose.yml up -d robot
python bridge/egm-bridge/egm_bridge_servo.py --host 192.168.125.100 --port 6515 --rosbridge-host 127.0.0.1 -v
```

`--host` must be the address the controller sends to. On a PC with several network ports, do not bind to `0.0.0.0`.
Then switch the motors on and press Play. The bridge should report about 250 Hz.

### First motion

1. Stand further away than 2.5 m or keep the headset on and the distance in view in the HUD.
2. Set the speed limit to 10 % with the buttons in the headset or in `tools/robot-console/robot_console.py`.
3. Press *Automatik*. The robot drives home, then along the path.
4. Walk up. The robot must slow down and stand still at 1.1 m.
5. Walk back, then take the headset off. The robot must stop within about a second.

The path in `ros2/docker/metamove_bridge/dpp_waypoints.yaml` belongs to the lab of the authors. **Teach your own** with
`tools/teach-path/teach_path.py` and your own MANUAL box with `tools/teach-box/teach_box.py` before the first motion.

## Tests

```bash
# nodes and bridge, no ROS needed
pip install pytest numpy pyyaml protobuf roslibpy
pytest ros2/docker/metamove_bridge/test bridge/egm-bridge

# whole chain against a simulated controller and headset, inside the ROS container
docker run --rm -v "$PWD":/repo -w /repo metamove/ros2:jazzy bash ros2/test/e2e/run.sh
```

## When it does not work

| Symptom | Cause | Remedy |
|---|---|---|
| Robot ignores commands, bridge shows 250 Hz | Packets come from the wrong address | `--host` = remote address of the EGM device |
| Bridge shows 0 Hz | RAPID stopped, wrong port, firewall | Press Play; compare port 6515 on both sides |
| Bridge in WSL2 receives nothing | WSL2 does not pass on incoming UDP reliably | Run the bridge on Windows |
| Event 40160 when loading | A second `main`, or `\PosCorrGain` in joint EGM | Use the module unchanged |
| Event 90515, tool speed violation | SafeMove limit of the cell | Lower `max_tcp_speed` in `robot_profile.yaml` |
| Nothing moves and no error | See the reason in the headset or on `/robot/status` | `ros2 topic echo /robot/status` |
