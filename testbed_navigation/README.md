# testbed_navigation

Modular ROS 2 Humble Nav2 navigation package for the **Testbed-T1.0.0** differential-drive robot, built directly from individual Nav2 plugin servers and lifecycle managers without wrapping `nav2_bringup`.

## Package Structure

```text
testbed_navigation/
├── config/
│   ├── amcl_params.yaml         # AMCL localization parameters (initial pose at 0.0, 5.0)
│   └── nav2_params.yaml         # Controller, planner, smoother, behavior, BT, costmaps, velocity smoother
├── launch/
│   ├── map_loader.launch.py     # Launches nav2_map_server + lifecycle_manager_map
│   ├── localization.launch.py   # Launches nav2_amcl + lifecycle_manager_localization
│   ├── navigation.launch.py     # Launches all Nav2 navigation plugin servers + lifecycle_manager_navigation
│   └── bringup_navigation.launch.py  # Convenience launch combining map_loader, localization, navigation (+ optional RViz2)
├── rviz/
│   └── nav2_view.rviz           # RViz2 layout with Map, LaserScan, ParticleCloud, Costmaps, Paths, and Nav2 Panel
├── scripts/
│   └── navigate_to_goal.py      # NavigateToPose action client CLI helper for testing goals
├── CMakeLists.txt
├── package.xml
└── README.md
```

## Approach & Selected Plugins

1. **Map Loading (`map_loader.launch.py`)**:
   - Uses `nav2_map_server` (`map_server`) with `testbed_bringup/maps/testbed_world.yaml` and a dedicated `nav2_lifecycle_manager` (`lifecycle_manager_map`).
2. **Localization (`localization.launch.py`, `amcl_params.yaml`)**:
   - Uses `nav2_amcl` (`amcl`) configured with `DifferentialMotionModel`, `likelihood_field` laser model, `base_frame_id: base_footprint`, `odom_frame_id: odom`, `scan_topic: /scan`, `laser_max_range: 12.0`, and `set_initial_pose: true` matching the Gazebo spawn pose `(0.0, 5.0, 0.0)`.
   - Managed by `lifecycle_manager_localization`.
3. **Navigation (`navigation.launch.py`, `nav2_params.yaml`)**:
   - **Global Planner**: `planner_server` with `nav2_navfn_planner/NavfnPlanner`.
   - **Local Controller**: `controller_server` with `dwb_core::DWBLocalPlanner`, `nav2_controller::SimpleProgressChecker`, and `nav2_controller::SimpleGoalChecker`.
   - **Path Smoother**: `smoother_server` with `nav2_smoother::SimpleSmoother`.
   - **Recovery Behaviors**: `behavior_server` with `nav2_behaviors/Spin`, `BackUp`, `DriveOnHeading`, `AssistedTeleop`, and `Wait`.
   - **Behavior Tree Navigator**: `bt_navigator` with ROS 2 Humble BT plugin libraries (`nav2_compute_path_to_pose_action_bt_node`, `nav2_follow_path_action_bt_node`, recovery nodes, etc.).
   - **Waypoint Follower & Velocity Smoother**: `waypoint_follower` (`WaitAtWaypoint`) and `velocity_smoother` (`cmd_vel_nav` -> `/cmd_vel`).
   - **Costmaps**: `global_costmap` (`static_layer`, `obstacle_layer`, `inflation_layer`) and `local_costmap` (`obstacle_layer`, `inflation_layer`), both using `robot_base_frame: base_footprint` and `robot_radius: 0.26` m (sized for Testbed-T1.0.0 to safely traverse the ~0.85 m doorways).

## Challenges Faced

- **Starter Code Bugs**: Fixed CMake build/install omissions (`ament_package()`, installing `maps` and `models`), incorrect map image path (`wrong_path_testbed_world.pgm`), ROS 1 plugin reference (`libgazebo_ros_control.so`), XML typo in `testbed.gazebo`, `use_sim_time` in `robot_description.launch.py`, and the 1.5 m LiDAR max range cap (increased to 12.0 m so AMCL and costmaps see surrounding room walls). See `bugs_and_fixes.txt` in the repository root for full details.
- **Costmap / TF / DDS Tuning**:
  - Gazebo `/clock` publishes at 10 Hz (`0.1 s` step), while `diff_drive_control` originally published `/tf` at `100 Hz`, intermittently saturating `controller_server`'s TF listener queue. Reducing `diff_drive_control` `<update_rate>` to `30` Hz, switching `local_costmap` to 2D `obstacle_layer`, and tuning `transform_tolerance` to `0.5 s` resolved the TF stalls across multi-room navigation runs (`0` `tf_help` errors).

## Usage

### 1. Build the Workspace

```bash
cd ~/assignment_ws
colcon build
source install/setup.bash
```

### 2. Launch Simulation

```bash
ros2 launch testbed_bringup testbed_full_bringup.launch.py
```

### 3. Launch Navigation Components Individually (in separate terminals)

```bash
# Terminal 2: Map Server
ros2 launch testbed_navigation map_loader.launch.py

# Terminal 3: AMCL Localization
ros2 launch testbed_navigation localization.launch.py

# Terminal 4: Nav2 Navigation Stack
ros2 launch testbed_navigation navigation.launch.py
```

Or launch all navigation components together with the Nav2 RViz2 layout:

```bash
ros2 launch testbed_navigation bringup_navigation.launch.py use_rviz:=true
```

### 4. Send a Navigation Goal

Use the **Nav2 Goal** tool in RViz2, or run the included action client script:

```bash
# Navigate within the starting room
ros2 run testbed_navigation navigate_to_goal.py 2.5 5.0 0.0

# Navigate through the doorway into the adjacent room
ros2 run testbed_navigation navigate_to_goal.py -5.0 5.0 3.14
```
