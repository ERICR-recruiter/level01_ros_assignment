# testbed_navigation
 
Nav2-based autonomous navigation for the differential-drive testbed robot in Gazebo (ROS 2 Humble).
The package loads a prebuilt map, localizes the robot with AMCL, and plans and follows paths to goals set in RViz.
 
## Package layout
 
```
testbed_navigation/
├── launch/
│   ├── map_loader.launch.py      # map_server + lifecycle manager + RViz
│   ├── localization.launch.py    # AMCL + lifecycle manager
│   └── navigation.launch.py      # planner, controller, smoother, behaviors, BT navigator
├── config/
│   ├── amcl_params.yaml          # AMCL parameters
│   └── nav2_params.yaml          # all Nav2 server parameters in one file
└── README.md
```
 
The map (`testbed_world.yaml` and its image) lives in `testbed_bringup/maps/`.
 
## Approach
 
The system is split into three layers, each in its own launch file with its own lifecycle manager. A failure in one layer can then be debugged without restarting the others.
 
1. **Map**: `nav2_map_server` serves the provided map on `/map` (Transient Local QoS).
2. **Localization**: `nav2_amcl` with a likelihood-field laser model publishes `map → odom`. The Gazebo diff-drive plugin already publishes `odom → base_footprint`, so the full tree is `map → odom → base_footprint → ...`.
3. **Navigation**: the standard Nav2 servers.
### Choices and reasons
 
| Component | Choice | Why |
|---|---|---|
| Global planner | `nav2_navfn_planner/NavfnPlanner` (Dijkstra, `use_astar: false`, `allow_unknown: true`) | Reliable on a small, mostly static 2D map, and the plugin ships with Nav2. Dijkstra gives the shortest path without heuristic tuning. |
| Path smoother | `nav2_smoother::SimpleSmoother` | Removes the grid-aligned kinks of the NavFn path, so the controller gets a smoother reference. |
| Controller | `nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController` | Suited to a differential-drive robot. It tracks a path at a fixed lookahead, slows on tight curves and near obstacles, and can rotate to the heading. `desired_linear_vel` is 0.3 m/s, which suits the small robot and the 3 m local window. |
| Progress and goal checkers | `SimpleProgressChecker`, `SimpleGoalChecker` (0.15 m, 0.15 rad) | Detects a stuck robot and ends the task when the goal tolerance is met. |
| Local costmap | Rolling 3 m × 3 m window in `odom`, obstacle layer (`/scan`) + inflation layer | Cheap and responsive for local obstacle avoidance. |
| Global costmap | Static layer + obstacle layer + inflation layer, in `map` | Plans on the known map while still marking obstacles the scan sees. |
| Behaviors | `spin`, `backup`, `wait` | The minimum set the recovery behaviors in the BT need. |
| BT navigator | Nav2's default `NavigateToPose` tree (compute path → follow path, with replanning and recovery) | Covers replanning when the path is blocked and runs the recovery behaviors above, so no custom tree was needed. |
 
The default BT plugins that ship with `nav2_bt_navigator` are used as-is. Only `NavigateToPose` goals (RViz 2D Goal Pose) are used, so no waypoint follower is launched.
 
## Build
 
```bash
cd ~/assignment_ws
colcon build --packages-select testbed_bringup testbed_description testbed_navigation
source install/setup.bash
```
 
Make sure `launch` and `config` are installed (`install(DIRECTORY launch config DESTINATION share/${PROJECT_NAME})`), and that `testbed_bringup` installs its `maps` directory.
 
Dependencies: `nav2_map_server`, `nav2_amcl`, `nav2_lifecycle_manager`, `nav2_controller`, `nav2_planner`, `nav2_smoother`, `nav2_behaviors`, and `nav2_bt_navigator` (ROS 2 Humble).
 
## Run
 
Start each command in its own terminal after sourcing the workspace, in this order. The map loader must start before localization, because AMCL needs `/map` and the map is published only once.
 
```bash
# 1. Simulation (Gazebo + robot + RViz base)
ros2 launch testbed_bringup testbed_full_bringup.launch.py
 
# 2. Map server + RViz
ros2 launch testbed_navigation map_loader.launch.py
 
# 3. AMCL localization
ros2 launch testbed_navigation localization.launch.py
 
# 4. Navigation stack
ros2 launch testbed_navigation navigation.launch.py
```
 
### Verifying each step
 
```bash
ros2 lifecycle get /map_server          # active [3]
ros2 lifecycle get /amcl                # active [3]
ros2 lifecycle get /controller_server   # active [3] (same for planner_server, smoother_server,
                                        #  behavior_server, bt_navigator)
ros2 run tf2_ros tf2_echo map odom      # streams once AMCL has a pose
```
 
## Demo
 
Video of localization (particles converging in RViz) and navigation (robot reaching a goal):
[Watch the demo](https://drive.google.com/file/d/1u7jfu34WeseV3PLaptOHGVZH_g07mg4v/view?usp=sharing)
 
## Challenges and how they were solved
 
- **Gazebo GUI crash** (`gzclient` Camera assertion). A rendering problem in the GUI, not in the robot description. Software rendering (`LIBGL_ALWAYS_SOFTWARE=1`) or running headless avoids it. The simulation server was unaffected.
- **Wrong AMCL initial pose.** The initial pose was first set to `x: 0, y: 0, yaw: 0`, which misaligned the scan, particles and robot with the map and made localization unusable. The robot is not spawned at the origin: it starts at about 5 m along the y axis. Setting the initial pose to the real spawn pose (in `amcl_params.yaml`, or with **2D Pose Estimate** in RViz) fixed the alignment.
## Contact
 
- **Name:** Priyam Adhikary
- **Email:** priyam.juee@gmail.com
- **Phone:** 8389916827
 