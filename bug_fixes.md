# Bug Fixes and Engineering Decisions

## Starter bugs fixed

1. **Incorrect map image path**
   - Problem: `testbed_bringup/maps/testbed_world.yaml` referenced
     `wrong_path_testbed_world.pgm`.
   - Fix: It now references `testbed_world.pgm`, which is installed beside the
     YAML file.

2. **Description CMake package call**
   - Problem: `testbed_description/CMakeLists.txt` ended with
     `ament_package` instead of `ament_package()`.
   - Fix: Added the missing function call, so CMake configuration is valid.

3. **Gazebo world launch argument was declared but not forwarded**
   - Problem: `spawn_playground.launch.py` declared a `world` argument but
     passed no `world` launch argument to the Gazebo launch include.
   - Fix: Forwarded `LaunchConfiguration('world')` to `gazebo.launch.py`.

4. **Map assets were not installed**
   - Problem: `testbed_bringup/CMakeLists.txt` installed only `launch`,
     so the map directory could be missing from the install workspace.
   - Fix: Added `maps` to the install directory list.

5. **Navigation package was missing**
   - Problem: The starter snapshot contained an empty `testbed_navigation`
     directory and no runnable package.
   - Fix: Added package metadata, launch files, configuration, and an
     executable initial-pose publisher.

6. **Local costmap dimensions had invalid parameter types**
   - Problem: `width: 3.0` and `height: 3.0` were loaded as floating-point
     parameters, but Humble's local costmap declares them as integers.
   - Fix: Changed both values to integers (`3`) to prevent
     `InvalidParameterTypeException`.

## Engineering decisions

- Kept Gazebo, robot description, and spawning unchanged except for fixing
  launch data flow.
- Used separate map, localization, and navigation launch files for an explicit
  modular workflow.
- Combined them in `bringup.launch.py` for a convenient end-to-end launch.
- Used Navfn for global planning and the Regulated Pure Pursuit controller for
  differential-drive local control.
- Used the existing `odom`, `base_footprint`, `/scan`, and
  `lidar_link_1` frames/topics.
- Published the initial pose from launch arguments because it makes headless
  bringup reproducible; RViz 2D Pose Estimate remains supported.
- Used lifecycle managers for map/AMCL and all navigation servers.
