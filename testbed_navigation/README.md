# Testbed navigation on ROS 2 Humble

This package connects the original Testbed-T1.0.0 Gazebo Classic model to Nav2.
An operator loads the supplied map, initializes the robot on it in RViz, and
sends a goal. Three launch files start and manage their own ROS nodes.

## Requirements and layout

Use Ubuntu 22.04, ROS 2 Humble Desktop, Gazebo Classic 11 with the ROS 2
plugins, RViz2, and a working graphical display. A physical robot is optional
and this configuration targets simulation. The manifests list runtime and test
dependencies for rosdep. Nav2 binary packages must be from Humble.

```text
level01_ros_assignment/
  testbed_description/    robot, sensors, meshes and RViz profiles
  testbed_gazebo/         Gazebo worlds, models and spawn launch files
  testbed_bringup/        full simulation launch and original map pair
  testbed_navigation/
    CMakeLists.txt        ament install rules and map launch test
    package.xml
    config/               map_server_params.yaml, amcl_params.yaml, nav2_params.yaml
    launch/               map_loader.launch.py, localization.launch.py, navigation.launch.py
    test/                 test_map_loader.py
    README.md
  BUGS_FIXED.txt          findings, fixes and method of verification
  evidence/               capture checklist and evidence status
```

## Build

Start with ROS 2 Humble Desktop installed and its apt repository configured.
Put this feature branch inside `~/assignment_ws/src/level01_ros_assignment`.
Copy the **repository**, not a previous build/install directory. For WSL on the
development machine, after the local commit you can create a Linux checkout:

```bash
mkdir -p ~/assignment_ws/src
read -r -p "Windows path to the committed assignment repository: " windows_repo
git clone --no-hardlinks -b feature/testbed-navigation \
  "$(wslpath -u "$windows_repo")" \
  ~/assignment_ws/src/level01_ros_assignment
```

On the Humble host:

```bash
source /opt/ros/humble/setup.bash
sudo apt update
sudo apt install -y python3-rosdep python3-colcon-common-extensions ros-humble-tf2-tools
# First rosdep use on this machine only:
[ -f /etc/ros/rosdep/sources.list.d/20-default.list ] || sudo rosdep init
rosdep update
cd ~/assignment_ws
rosdep install --from-paths src --ignore-src --rosdistro humble -r -y
colcon build --symlink-install
source install/setup.bash
ros2 pkg list | grep '^testbed_'
ros2 pkg prefix testbed_navigation
# Exercise the installed map launch alone, before starting the four terminals.
ROS_DOMAIN_ID=57 colcon test --packages-select testbed_navigation --event-handlers console_direct+
colcon test-result --verbose
```

The map test starts the real server and lifecycle manager, subscribes with
transient-local QoS, and checks the grid's frame, dimensions, origin,
resolution and cell classes. Use an unused domain for the test. Run
`colcon test` and `colcon test-result --verbose` to include the starter
packages' existing test targets as well.

## Four-terminal workflow

In **every terminal** first run:

```bash
source /opt/ros/humble/setup.bash
source ~/assignment_ws/install/setup.bash
```

1. **Simulation.** Run `ros2 launch testbed_bringup testbed_full_bringup.launch.py`.
   Wait for the robot to spawn in the playground, unpause Gazebo, and confirm
   that simulation time and laser data advance. RViz uses the map frame, which
   becomes available as localization comes online.
2. **Map.** Run `ros2 launch testbed_navigation map_loader.launch.py`. The
   dedicated lifecycle manager activates `map_server`. Its default YAML path
   comes from the installed bringup share, and its PGM path is relative to the
   YAML. To load another map, append `map:=/absolute/path/to/map.yaml`.
   The RViz Map display subscribes to the retained grid.
3. **Localization.** Run `ros2 launch testbed_navigation localization.launch.py`.
   In RViz select **2D Pose Estimate**. Click the robot's approximate position
   and drag the arrow in its heading. The default Gazebo spawn is x=0, y=5,
   yaw=0 in world coordinates. Use that as a starting estimate and align the
   scan with the map walls. Gazebo world and saved map coordinates can differ.
   Confirm that `map -> base_footprint` resolves before starting navigation.
4. **Navigation.** Run `ros2 launch testbed_navigation navigation.launch.py`.
   Wait for the planner, controller, behavior server and BT navigator to become
   active. In RViz select **2D Goal Pose**, then click and drag in clear map
   space to specify the destination and heading. The displayed path is on
   `/plan`. Watch Gazebo for actual motion.

For an action result and feedback, use a fifth, sourced terminal. With the
robot localized near (0, 5), the following is a short example toward +x. The
provided map raster is free along this segment. Check the current scan,
localization and costmap before using it or choose another clear goal.

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: 1.0, y: 5.0}, orientation: {w: 1.0}}}}" \
  --feedback
```

Record the final status. Acceptance only means that the action server received
the request. For an avoidance demonstration, choose a second reachable goal
whose straight line crosses a mapped obstacle and observe the route around it.

## How the components fit together

| Stage | Inputs and output | Configuration decision |
| --- | --- | --- |
| Map server | Loads the original 405 × 400 PGM at 0.05 m/cell and publishes /map | Reads the installed YAML override; transient-local delivery supports late subscribers. |
| AMCL | Matches /scan to /map and uses odometry to publish map → odom | Differential motion model, likelihood-field laser model, 500–2,000 particles, 60 beams and a user-supplied initial pose. |
| Planner | Uses the global costmap to produce a path in map coordinates | NavFn with A* suits the supplied 2D occupancy grid. Unknown cells are excluded. The map, live obstacles and inflation all contribute to the global costmap. |
| Controller | Evaluates short motions against the local costmap and sends /cmd_vel | DWB samples forward and angular motion with zero lateral speed for the differential drive. Limits are 0.25 m/s and 0.8 rad/s; XY/yaw goal tolerances are 0.15 m and 0.20 rad. |
| Recovery and coordination | NavigateToPose runs the installed Humble replanning/recovery XML | The tree uses planner ID GridBased and controller ID FollowPath. It can clear costmaps, spin, wait and back up. The behavior server consumes the local footprint and raw costmap for collision checks. |
| Startup | Three independent lifecycle managers configure and activate their own node lists | Map and AMCL can be tested separately. Navigation starts the servers before BT Navigator. All stages use the Gazebo clock. |

The local costmap is a 5 m rolling window in odom. Both costmaps use a circular
footprint around base_footprint to cover the offset chassis and wheels while
turning. After applying the mesh scales and joint offsets, the farthest collision
vertex was 0.3073 m from the frame origin in the ground plane. Both costmaps
use a 0.33 m radius plus 0.01 m padding and a 0.55 m inflation radius. This
conservative circle can exclude a passage that a precisely oriented rectangular
footprint could fit. Controller settings are starting values pending simulation.

The original ray model publishes a 300-sample planar scan at a requested 30 Hz.
The configured range is now 0.10–8.0 m. Shorter marking/clearing distances keep
each costmap update within the useful part of the scan. The robot retains its
supplied differential drive, IMU, CAD meshes, world and map image.

## Topics, frames and diagnostics

These are names resolved from the source for the unnamespaced four-terminal
workflow. Verify the running graph on the Humble host.

| ROS interface | Producer → consumer |
| --- | --- |
| /clock | Gazebo → simulation-time nodes |
| /robot_description | robot_state_publisher → spawner and RViz |
| /scan, frame lidar_link_1 | Gazebo ray plugin → AMCL and both obstacle layers |
| /odom and odom → base_footprint | Gazebo differential drive → Nav2 |
| base_footprint → base_link → lidar_link_1 | robot_state_publisher, fixed URDF joints |
| /initialpose, /amcl_pose, map → odom | RViz supplies the estimate; AMCL publishes pose and map correction |
| /goal_pose or /navigate_to_pose | RViz goal or action client → BT Navigator |
| /cmd_vel | Controller or active recovery → Gazebo drive |
| /global_costmap/costmap, /local_costmap/costmap | Planner and controller costmaps → visualization/debugging |

In a sourced terminal, check each stage before continuing:

```bash
ros2 node list
ros2 topic list
ros2 topic echo /clock --once
ros2 topic echo /scan --once --qos-reliability best_effort --field header
ros2 topic echo /odom --once --field child_frame_id
ros2 topic echo /tf --once
ros2 lifecycle get /map_server
ros2 topic echo /map --once --qos-durability transient_local --field info
ros2 lifecycle get /amcl
ros2 topic echo /amcl_pose --once --qos-durability transient_local
ros2 run tf2_tools view_frames
# Each echo below streams. Stop it with Ctrl+C after confirming the transform.
ros2 run tf2_ros tf2_echo base_footprint lidar_link_1
ros2 run tf2_ros tf2_echo map base_footprint
for node in planner_server controller_server behavior_server bt_navigator; do
  ros2 lifecycle get "/$node"
done
ros2 action list -t
ros2 action info /navigate_to_pose
ros2 topic info /cmd_vel --verbose
```

- **No map in RViz.** Check the installed map YAML and image, active map_server,
  /map QoS, and the map display's fixed frame. Use the map-only test to isolate
  installation and lifecycle failures.
- **Map visible, robot missing or misplaced.** Check /clock, set the initial
  pose, then inspect each TF link and the scan stamp/frame. In RViz, matching
  walls should coincide with laser returns as the robot moves. In a largely
  empty or symmetric area, AMCL may need a better initial estimate.
- **Server stuck configuring.** Inspect the earliest error from the named
  server. Verify the Humble plugin package is installed, plugin class strings
  match the distro, and the upstream stages are active. Stop an old launch
  before restarting its stage so each node has exactly one manager.
- **Goal aborts or robot stays still.** Check the global path, /cmd_vel,
  /odom and /clock while the goal is active. In RViz add Map displays for both
  costmaps and look for occupied goals or blocked corridors. A path with no
  velocity suggests a controller/TF issue; velocity with no odometry change
  points toward the simulator, drive, or paused physics.

## Verification record

The implementation was validated by GitHub Actions run [#46238095060](https://github.com/ItsVishal5346/level01_ros_assignment/actions/runs/46238095060) on Ubuntu 22.04 with ROS 2 Humble. The job completed successfully and:

- Built all four workspace packages with `colcon build --symlink-install`.
- Passed the map-server integration test.
- Started the Testbed Gazebo simulation and RViz.
- Activated the manual Nav2 servers and localized with AMCL.
- Sent a `/navigate_to_pose` goal in the `map` frame to (1.00, 5.00); the action result was `SUCCEEDED`.
- Measured approximately 0.853 m of displacement in Gazebo and ROS odometry.
- Measured 189 final laser hits, with 98.94% within 0.20 m of mapped walls and a median wall distance of 0.0296 m.

The workflow's `testbed-humble` artifact contains six genuine screenshots and the build, map, localization, TF, Gazebo, odometry, navigation and alignment logs. See [the evidence record](../evidence/README.md) for the download link and inventory.

This verifies one successful clear-space navigation goal. A separate obstacle-course/collision-avoidance trial and a standalone video are not claimed as completed. The earlier Windows-only CMake failures are superseded by the successful Ubuntu 22.04/Humble CI build.

Reference configuration and trees come from the [Humble Nav2 source](https://github.com/ros-navigation/navigation2/tree/humble). The three launch files directly start the component executables.
