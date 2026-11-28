# testbed_navigation

A modular ROS 2 Humble Nav2 configuration for the ERIC Robotics Testbed-T1.0.0.
The package starts the map server, AMCL localization, and the core Nav2
navigation servers in separate launch files. It deliberately does not call
`nav2_bringup`.

## Robot interfaces taken from the supplied starter files

| Interface | Value | Source |
|---|---|---|
| Laser scan | `/scan` | `testbed_description/urdf/testbed.gazebo` |
| Odometry | `/odom` | Gazebo differential-drive plugin |
| Velocity command | `/cmd_vel` (relative `cmd_vel`) | Gazebo differential-drive plugin |
| Map frame | `map` | Nav2 map/localization configuration |
| Odometry frame | `odom` | Gazebo differential-drive plugin |
| Robot base frame | `base_footprint` | Gazebo differential-drive plugin |
| Laser frame | `lidar_link_1` | Gazebo ray sensor plugin |

The provided LiDAR is configured with a 0.10 m minimum and 1.50 m maximum
range. The costmap observation ranges are kept within that sensor range.

## Package layout

```text
testbed_navigation/
├── config/
│   ├── amcl_params.yaml
│   └── nav2_params.yaml
├── launch/
│   ├── map_loader.launch.py
│   ├── localization.launch.py
│   └── navigation.launch.py
├── CMakeLists.txt
├── package.xml
└── README.md
```

## Dependencies

Install ROS 2 Humble and the Nav2/Gazebo dependencies on Ubuntu 22.04. The
package requires at least the following ROS packages:

- `nav2_map_server`, `nav2_amcl`, `nav2_lifecycle_manager`
- `nav2_planner`, `nav2_controller`, `nav2_behaviors`, `nav2_bt_navigator`
- `nav2_navfn_planner`, `dwb_core`, `dwb_plugins`, `nav2_costmap_2d`
- `launch`, `launch_ros`, `ament_index_python`

The robot simulation additionally requires the dependencies listed by the
starter packages, including Gazebo Classic ROS integration, RViz, xacro and
robot_state_publisher.

## Build

From the workspace root (the directory containing `src/`):

```bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Launch order

Open a separate terminal for each command and source the workspace in every
terminal.

1. Start the robot simulation and RViz:

   ```bash
   ros2 launch testbed_bringup testbed_full_bringup.launch.py
   ```

2. Start the map server:

   ```bash
   ros2 launch testbed_navigation map_loader.launch.py
   ```

   The default map is installed from
   `testbed_bringup/maps/testbed_world.yaml`. A different map can be selected
   with `map:=/absolute/path/to/map.yaml`.

3. Start AMCL after the map server is active:

   ```bash
   ros2 launch testbed_navigation localization.launch.py
   ```

4. Start the planner, controller, behavior server and BT navigator:

   ```bash
   ros2 launch testbed_navigation navigation.launch.py
   ```

All launch files accept `use_sim_time:=true|false`; the default is `true` for
Gazebo simulation.

## Localization and navigation checks

- In RViz, set the Fixed Frame to `map` and display the `/map` and `/scan`
  topics.
- Provide an initial pose estimate to AMCL using RViz's **2D Pose Estimate**
  tool after the map and robot transforms are available.
- Check that the `map -> odom -> base_footprint` transform chain is present.
- Check lifecycle states with `ros2 lifecycle nodes` and `ros2 node list`.
- Send a `NavigateToPose` goal using the Nav2 Goal tool in RViz or a Nav2
  action client, then observe the robot and costmaps.

## Configuration choices

- AMCL uses a differential-drive motion model and the robot's `/scan`,
  `base_footprint`, and `odom` interfaces.
- The global planner uses NavFn (`nav2_navfn_planner/NavfnPlanner`).
- The local controller uses DWB (`dwb_core::DWBLocalPlanner`) with a modest
  forward speed appropriate for a small testbed.
- The global costmap combines the supplied static map, live laser obstacles,
  and inflation. The local costmap is a rolling window in the `odom` frame.
- The BT Navigator uses Nav2 Humble’s built-in behavior-tree plugin library set; no incomplete custom override is supplied.
- Lifecycle managers activate the map server, AMCL, and navigation servers.

## Known limitations / verification status

This implementation was prepared from inspection of the supplied source files and the ROS 2 Humble Nav2 API/configuration references.
It has **not** been built with ROS 2 Humble or exercised in Gazebo/RViz in this
submission environment. Plugin availability, parameter compatibility and
runtime topic behavior must be confirmed with a Humble build and simulation.
The package manifest currently contains `your_email@example.com` as a placeholder maintainer email; replace it with your real email before submitting. The assignment's requested demonstration screenshots/video should be added
after a successful run; no simulated result is claimed here.
