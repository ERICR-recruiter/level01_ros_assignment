# Level 1: ROS2 Navigation Assignment - Chaitanya Belekar

## Overview

This repository implements the ERIC Robotics Level 01 ROS 2 navigation
assignment for the Testbed-T1.0.0 robot. The solution uses ROS 2 Humble,
Gazebo Classic, and Nav2 while starting the map server, AMCL, planner,
controller, costmaps, behavior server, behavior-tree navigator, and waypoint
follower as separate, configurable lifecycle nodes.

The implementation is organized so each navigation subsystem can be launched
independently or brought up together.

## Repository Structure

```text
level01_ros_assignment/
├── testbed_description/
│   ├── launch/
│   ├── meshes/
│   ├── rviz/
│   └── urdf/
├── testbed_gazebo/
│   ├── launch/
│   ├── models/
│   └── worlds/
├── testbed_bringup/
│   ├── launch/
│   └── maps/
├── testbed_navigation/
│   ├── config/
│   │   ├── amcl_params.yaml
│   │   └── nav2_params.yaml
│   ├── launch/
│   │   ├── bringup.launch.py
│   │   ├── localization.launch.py
│   │   ├── map_loader.launch.py
│   │   └── navigation.launch.py
│   └── scripts/
│       └── publish_initial_pose.py
├── bug_fixes.md
└── README.md
```

## Implemented Architecture

```text
Gazebo Classic
  /scan -> lidar_link_1
  /odom -> odom -> base_footprint
  /cmd_vel <- Nav2 controller

TF
  map -> odom -> base_footprint -> base_link -> lidar_link_1

Map and localization
  map_server -> /map
  AMCL -> map to odom transform

Navigation
  planner_server -> Navfn global planner -> global costmap
  controller_server -> Regulated Pure Pursuit -> local costmap
  behavior_server -> Spin, BackUp, and Wait
  bt_navigator -> navigate-to-pose and navigate-through-poses
  waypoint_follower -> follow-waypoints
```

## Prerequisites

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic
- RViz 2
- Nav2

If Nav2 or Gazebo ROS packages are not already installed:

```bash
sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup
sudo apt install ros-humble-gazebo-ros-pkgs ros-humble-rviz2
```

## Build

```bash
cd <workspace>
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Launch the Simulation

```bash
ros2 launch testbed_bringup testbed_full_bringup.launch.py
```

This starts the Gazebo world, spawns `testbed`, publishes the robot
description and TF, and opens RViz.

## Launch Map and Localization

Start the map server and AMCL together:

```bash
ros2 launch testbed_navigation localization.launch.py
```

Start only the map server:

```bash
ros2 launch testbed_navigation map_loader.launch.py
```

The localization launch publishes an initial pose automatically. The defaults
match the Gazebo spawn pose:

```bash
ros2 launch testbed_navigation localization.launch.py \
  initial_pose_x:=0.0 \
  initial_pose_y:=5.0 \
  initial_pose_yaw:=0.0
```

Automatic publication can be disabled:

```bash
ros2 launch testbed_navigation localization.launch.py \
  publish_initial_pose:=false
```

RViz's **2D Pose Estimate** tool can also initialize AMCL.

## Launch Navigation

Start the planner, controller, costmaps, behavior server, BT navigator,
waypoint follower, and navigation lifecycle manager:

```bash
ros2 launch testbed_navigation navigation.launch.py
```

Start the complete localization and navigation stack:

```bash
ros2 launch testbed_navigation bringup.launch.py
```

Start simulation and navigation together:

```bash
ros2 launch testbed_bringup testbed_full_bringup.launch.py navigation:=true
```

## Sending a Navigation Goal

1. Wait for the map, `/scan`, `/odom`, costmaps, and AMCL map-to-odom TF.
2. Set the robot pose with RViz **2D Pose Estimate** if needed.
3. Select **2D Goal Pose** in RViz.
4. Click and drag to set the destination and heading.
5. Monitor the global plan, local costmap, and `/cmd_vel`.

## Configuration

### [AMCL configuration](testbed_navigation/config/amcl_params.yaml)

- Frame configuration: `map`, `odom`, and `base_footprint`
- Scan topic: `/scan`
- Laser model: likelihood field
- Differential-drive motion model
- Tuned particle count and update thresholds
- Automatic initial-pose support

### [Nav2 configuration](testbed_navigation/config/nav2_params.yaml)

- `NavfnPlanner` for global planning
- `RegulatedPurePursuitController` for differential-drive control
- Static, obstacle, and inflation layers for the global costmap
- Obstacle and inflation layers for the rolling local costmap
- Spin, backup, and wait behaviors
- Navigate-to-pose and navigate-through-poses behavior trees
- Waypoint follower with wait-at-waypoint support
- `use_sim_time: true` for Gazebo and the full Nav2 stack

## Verification Commands

```bash
ros2 topic echo /scan --once
ros2 topic echo /odom --once
ros2 topic echo /map --once
ros2 run tf2_ros tf2_echo map odom
ros2 run tf2_ros tf2_echo odom base_footprint
```

Lifecycle checks:

```bash
ros2 lifecycle get /map_server
ros2 lifecycle get /amcl
ros2 lifecycle get /planner_server
ros2 lifecycle get /controller_server
ros2 lifecycle get /behavior_server
ros2 lifecycle get /bt_navigator
ros2 lifecycle get /waypoint_follower
```

Navigation actions:

```bash
ros2 action list | grep -E 'navigate_to_pose|navigate_through_poses|follow_waypoints'
ros2 action info /navigate_to_pose
```

Costmaps and velocity:

```bash
ros2 topic echo /global_costmap/costmap --once
ros2 topic echo /local_costmap/costmap --once
ros2 topic echo /cmd_vel --once
```

## Validation Status

- **Build-verified:** all four workspace packages build successfully.
- **Launch-verified:** map server, AMCL, planner, controller, behavior server,
  BT navigator, waypoint follower, and lifecycle managers launch from the
  modular bringup.
- **Localization runtime-verified:** with Gazebo absent, the map server and
  AMCL reached the active lifecycle state and the testbed map was loaded.
- **Simulation-runtime limitation:** Gazebo Classic segfaulted in this host
  environment, and RViz encountered a Snap/GLIBC library conflict. Navigation
  goal execution could not be claimed as runtime-verified here.

Implementation fixes and engineering decisions are documented in
[bug_fixes.md](bug_fixes.md).

## Deliverables

1. **Completed `testbed_navigation` package**
   - `testbed_navigation/config/amcl_params.yaml` contains the AMCL and
     localization configuration.
   - `testbed_navigation/config/nav2_params.yaml` contains the planner,
     controller, behavior, costmap, BT, and waypoint configuration.
   - `testbed_navigation/launch/map_loader.launch.py` starts the map server and
     map lifecycle manager.
   - `testbed_navigation/launch/localization.launch.py` starts the map server
     and AMCL, and can publish the initial pose.
   - `testbed_navigation/launch/navigation.launch.py` starts the Nav2
     navigation servers.
   - `testbed_navigation/launch/bringup.launch.py` provides the complete
     localization and navigation bringup.

2. **Approach and challenge documentation**
   - This README describes the architecture, launch workflow, configuration,
     verification commands, and current host limitations.
   - [bug_fixes.md](bug_fixes.md) documents starter bugs and implementation
     decisions.

3. **Localization and navigation evidence**
   - Place screenshots or a short video in `docs/evidence/` before submission.
   - Recommended evidence:
     - Gazebo environment with the Testbed-T1.0.0 robot.
     - RViz map and robot after AMCL localization.
     - RViz 2D Goal Pose and the generated global path.
     - Local costmap and `/cmd_vel` while the robot moves.
   - Recommended video length: 30-90 seconds.

Evidence must show successful runtime behavior after Gazebo and RViz are
working in the submission environment. It should not be claimed until it is
captured locally.

## Evaluation Criteria

- **Functional manual navigation setup:** map server, AMCL, planner,
  controller, costmaps, behavior server, BT navigator, and waypoint follower
  are configured and launched directly rather than through `nav2_bringup`.
- **Clear configuration:** AMCL and Nav2 parameters are separated into readable
  YAML files.
- **Modular implementation:** map loading, localization, navigation, and
  combined bringup are available as separate launch files.
- **Documented implementation:** launch commands, TF relationships, lifecycle
  checks, and expected runtime verification are included.
- **Successful simulation:** runtime goal execution must be demonstrated on the
  reviewer/submission machine. The current workspace build and launch checks
  pass, but Gazebo/RViz host crashes prevented generating the final navigation
  recording here.

## Notes

- The starter map YAML now references the included `testbed_world.pgm`.
- The map directory is installed through `testbed_bringup`.
- The local costmap dimensions use Humble-compatible integer values.
- Gazebo, robot description, odometry, and sensor frames are reused rather than
  replaced.

## Contact Info

- Name: Chaitanya Belekar
- Contact number: 9156567958
- Email Address: chaitanyabelekar18@gmail.com
