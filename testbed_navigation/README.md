# testbed_navigation

Manual ROS 2 Humble Nav2 package for the **Testbed-T1.0.0** robot, built using individual Nav2 lifecycle nodes and plugins rather than `nav2_bringup`.

## Package Structure

```text
testbed_navigation/
├── CMakeLists.txt
├── package.xml
├── README.md
├── config/
│   ├── map_server_params.yaml   # Map server topic/frame configuration
│   ├── amcl_params.yaml         # AMCL localization parameters & initial pose
│   └── nav2_params.yaml         # Planner, controller (DWB), costmaps, BT, behaviors, smoother
├── launch/
│   ├── map_loader.launch.py     # Launches map_server + lifecycle_manager_map
│   ├── localization.launch.py   # Launches amcl + lifecycle_manager_localization
│   └── navigation.launch.py     # Launches Nav2 navigation nodes + lifecycle_manager_navigation
└── scripts/
    └── send_goal.py             # CLI NavigateToPose action client
```

## Approach & Modular Design

1. **Map Loading (`map_loader.launch.py`)**:
   - Launches `nav2_map_server/map_server` with `testbed_bringup/maps/testbed_world.yaml` and a dedicated `nav2_lifecycle_manager` (`lifecycle_manager_map`) with `autostart: true` and `use_sim_time: true`.
2. **Localization (`localization.launch.py`)**:
   - Launches `nav2_amcl/amcl` configured with `nav2_amcl::DifferentialMotionModel`, `base_frame_id: base_footprint`, `odom_frame_id: odom`, `global_frame_id: map`, `scan_topic: scan`, and initial pose matching the Gazebo spawn pose `(0.0, 5.0, 0.0)`, managed by `lifecycle_manager_localization`.
3. **Navigation (`navigation.launch.py`)**:
   - Manually launches and configures each Nav2 server independently:
     - `controller_server` (`dwb_core::DWBLocalPlanner` + `nav2_controller::SimpleProgressChecker` + `nav2_controller::SimpleGoalChecker`)
     - `planner_server` (`nav2_navfn_planner/NavfnPlanner`)
     - `smoother_server` (`nav2_smoother::SimpleSmoother`)
     - `behavior_server` (`nav2_behaviors/Spin`, `BackUp`, `DriveOnHeading`, `Wait`, `AssistedTeleop`)
     - `bt_navigator` (standard Nav2 behavior tree plugins)
     - `waypoint_follower` (`nav2_waypoint_follower::WaitAtWaypoint`)
     - `velocity_smoother` (remapping `cmd_vel_nav` -> `cmd_vel`)
     - `lifecycle_manager_navigation` managing all 7 navigation nodes.

## Usage

Run each component in its own terminal (after `colcon build` and `source ~/assignment_ws/install/setup.bash`):

```bash
# 1. Start simulation (Gazebo + RViz + robot_state_publisher)
ros2 launch testbed_bringup testbed_full_bringup.launch.py

# 2. Load the map
ros2 launch testbed_navigation map_loader.launch.py

# 3. Start AMCL localization
ros2 launch testbed_navigation localization.launch.py

# 4. Start Nav2 navigation stack
ros2 launch testbed_navigation navigation.launch.py

# 5. Send a goal via RViz (2D Goal Pose) or CLI:
ros2 run testbed_navigation send_goal.py 2.0 2.0
```

## Challenges Faced

- **Starter Simulation & Build Bugs:** Fixed CMake syntax/install errors, broken map image filename, legacy ROS 1 plugin reference, malformed XML tag, `use_sim_time` mismatch on `robot_state_publisher`, and a 1.5 m LiDAR max-range cap that caused all laser scans to report `.inf` in the large test room (documented in `../bugs_identified.txt`).
- **Frame Alignment:** Verified `base_footprint` as the `robot_base_frame` across AMCL, `bt_navigator`, `behavior_server`, and both costmaps to match the `libgazebo_ros_diff_drive.so` odometry TF (`odom -> base_footprint`).
- **DDS Stability:** Used `rmw_cyclonedds_cpp` as recommended in `help.md` for reliable Nav2 lifecycle and action communication.
