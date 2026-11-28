# testbed_navigation

Manual Nav2 bringup for **Testbed-T1.0.0** (ROS 2 Humble). Instead of `nav2_bringup`,
each Nav2 component is launched individually and configured with its own plugins.

## Layout
- `launch/map_loader.launch.py` - map_server + lifecycle manager
- `launch/localization.launch.py` - amcl + lifecycle manager
- `launch/navigation.launch.py` - planner, controller, behaviors, bt_navigator + lifecycle manager
- `launch/testbed_navigation_all.launch.py` - all of the above + RViz
- `config/amcl_params.yaml`, `config/nav2_params.yaml`
- `behavior_trees/navigate_to_pose.xml`
- `rviz/navigation.rviz`

## Design
| Component | Node | Plugin(s) | Action / output |
|---|---|---|---|
| Map | `map_server` | - | `/map` (frame `map`) |
| Localization | `amcl` | `nav2_amcl::DifferentialMotionModel`, likelihood-field laser model | TF `map -> odom` |
| Global planner | `planner_server` | `nav2_navfn_planner/NavfnPlanner` | `/compute_path_to_pose` |
| Controller | `controller_server` | `RegulatedPurePursuitController`, `SimpleProgressChecker`, `SimpleGoalChecker` | `/follow_path` -> `/cmd_vel` |
| Costmaps | inside planner/controller | `StaticLayer`, `ObstacleLayer` (`/scan`), `InflationLayer` | `/global_costmap`, `/local_costmap` |
| Recoveries | `behavior_server` | `Spin`, `BackUp`, `Wait` | `/spin`, `/backup`, `/wait` |
| Navigator | `bt_navigator` | custom BT XML (replan at 1 Hz, recoveries) | `/navigate_to_pose` |

Each launch file has its own `lifecycle_manager` with `autostart: true`, so the three stages
can be started, tested and restarted independently. In `navigation.launch.py`, `bt_navigator`
is last in the lifecycle list so the action servers it calls exist before it loads its tree.

Key choices:
- **Initial pose** (0, 5, 0) = Gazebo spawn pose; the map origin matches the Gazebo world origin
  (verified by overlaying the world's collision geometry on the map).
- **Footprint** measured from the STL meshes in the `base_footprint` frame.
- **RPP controller** chosen for a simple, robust differential-drive setup.

## Usage
    cd ~/assignment_ws && colcon build && source install/setup.bash
    export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

    ros2 launch testbed_bringup testbed_full_bringup.launch.py   # T1: simulation
    ros2 launch testbed_navigation map_loader.launch.py          # T2
    ros2 launch testbed_navigation localization.launch.py        # T3
    ros2 launch testbed_navigation navigation.launch.py          # T4
    rviz2 -d install/testbed_navigation/share/testbed_navigation/rviz/navigation.rviz --ros-args -p use_sim_time:=true   # T5

Send a goal with **2D Goal Pose** in RViz, or call the action directly:

    ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
    "{pose: {header: {frame_id: map}, pose: {position: {x: 3.0, y: 5.0}, orientation: {w: 1.0}}}}" --feedback

## Process
1. Built the starter workspace and fixed the bugs found (see `../BUGS_FIXED.txt`).
2. Verified the map against the Gazebo world and chose the AMCL initial pose from the spawn pose.
3. Brought up map_server alone, then AMCL, then the navigation servers, testing each stage.

## Challenges
- Starter bugs (build error, wrong map path, sim-time mismatch, 1.5 m lidar) had to be fixed
  before localization was possible.
- Gazebo GUI crashed when launched from the VS Code (snap) terminal under Wayland;
  launching from a normal terminal fixed it.
- Mixed RMW implementations across terminals made nodes invisible to each other;
  fixed by setting RMW_IMPLEMENTATION in ~/.bashrc.

## Results
NavigateToPose goal to (3.0, 5.0) sent with `ros2 action send_goal`: robot localized with AMCL,
followed the NavFn path with RPP and finished with status SUCCEEDED, 0 recoveries
(demo video attached to the PR).
