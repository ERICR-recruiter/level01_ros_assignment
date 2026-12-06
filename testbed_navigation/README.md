# testbed_navigation

Manual Nav2 setup for the Testbed-T1.0.0 robot (ROS 2 Humble, Gazebo Classic 11).
The stack is built from individual Nav2 plugins and nodes, without `nav2_bringup`.

## Package contents

- `config/amcl_params.yaml`: AMCL localization parameters
- `config/nav2_params.yaml`: planner, controller, behaviors, BT navigator, costmaps
- `launch/map_loader.launch.py`: map_server + lifecycle manager
- `launch/localization.launch.py`: map_server + amcl + lifecycle manager
- `launch/navigation.launch.py`: controller, planner, behavior, bt_navigator + lifecycle manager
- `media/`: screenshots

## How to run

Build:

```bash
cd ~/assignment_ws
colcon build --symlink-install --base-paths src
source install/setup.bash
```

Run each in its own terminal (source ROS and the workspace in each):

```bash
ros2 launch testbed_bringup testbed_full_bringup.launch.py
ros2 launch testbed_navigation localization.launch.py
ros2 launch testbed_navigation navigation.launch.py
```

To test the map alone: `ros2 launch testbed_navigation map_loader.launch.py`.

In RViz set Fixed Frame to `map`, add the `/map` display (Durability Policy: Transient Local),
then send a goal with 2D Goal Pose. The initial pose is set in `amcl_params.yaml`
(x -0.042, y 4.93, yaw -0.105), matching the robot's spawn position.

## Design choices

| Component | Plugin | Why |
|---|---|---|
| Map | nav2_map_server | Loads testbed_bringup/maps/testbed_world.yaml |
| Localization | nav2_amcl (likelihood field, differential motion model) | Standard for a diff-drive robot with a lidar |
| Global planner | nav2_navfn_planner/NavfnPlanner | Simple and reliable for basic navigation |
| Local controller | dwb_core::DWBLocalPlanner | Basic and well documented |
| Behaviors | spin, backup, wait | Minimum recovery set |
| BT navigator | default Nav2 behavior trees | Full plugin list in nav2_params.yaml |
| Costmaps | static, obstacle/voxel and inflation layers | Standard layering |

Frames: map, odom, base_footprint. Scan topic: /scan. Everything uses simulation time.
Each launch file has its own lifecycle manager so the stages can be tested independently.

## Bugs found in the starter code

See `bugs_found.txt` in the repository root. Five bugs were fixed: a CMake syntax error,
a too-short lidar range, a wrong map image path, and two missing install entries (maps and models).

## Process

1. Set up the workspace and built the starter code, fixing build errors.
2. Launched the simulation and inspected topics, frames, lidar and odometry to find runtime bugs.
3. Created testbed_navigation and wrote the map loader first, then localization, then navigation,
   testing each stage before moving on.
4. Set the initial pose, verified that laser scans lined up with the map walls,
   then sent navigation goals from RViz.

## Challenges

- Duplicate package names: colcon found several copies of the repo and refused to build.
  Fixed by building from the workspace with `--base-paths src`.
- Map not found: the maps folder was not installed.
- BT navigator failed to load: the default tree uses RemovePassedGoals, which was missing from
  plugin_lib_names. Added the full plugin list.
- YAML paste error: a duplicated key broke parsing of nav2_params.yaml; found with a YAML check.
- Stale processes: old Gazebo and Nav2 nodes kept running and caused confusing errors.
- Initial pose: AMCL needed a correct starting pose, read from Gazebo and stored in the params file.

## Results

![Localization](media/01_localization.png)

![Planned path](media/02_planned_path.png)

![Goal reached](media/03_goal_reached.png)