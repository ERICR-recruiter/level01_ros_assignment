# Pull Request: Level 1 ROS 2 Navigation Assignment – Manual Nav2 Integration

## Summary
- Fixes identified in the starter repository are documented in `BUGS_FIXED.txt`.
- Adds the `testbed_navigation` package with separate map loading, AMCL localization, and manual Nav2 navigation launch files.
- Configures map_server, AMCL, NavFn planner, DWB controller, behavior server, BT Navigator, costmaps, and lifecycle management.
- Includes a Humble GitHub Actions workflow for the feature branch and pull requests targeting `main`.

## Validation
Successful GitHub Actions run: https://github.com/ItsVishal5346/level01_ros_assignment/actions/runs/46238095060

- Ubuntu 22.04 / ROS 2 Humble: all four packages built successfully.
- Map-server integration test passed.
- Gazebo and RViz launched; AMCL localization and Nav2 servers became active.
- `/navigate_to_pose` goal in the `map` frame to (1.00, 5.00) returned `SUCCEEDED`.
- Gazebo pose and ROS odometry each recorded approximately 0.853 m displacement.
- 189 final laser hits were measured; 98.94% were within 0.20 m of mapped walls (median distance 0.0296 m).

## Evidence

Six genuine screenshots have been committed to the repository:

- `evidence/screenshots/01-gazebo.png`
- `evidence/screenshots/02-map.png`
- `evidence/screenshots/03-localization.png`
- `evidence/screenshots/04-goal.png`
- `evidence/screenshots/05-motion.png`
- `evidence/screenshots/06-result.png`

Supporting validation logs are committed under `evidence/logs/`.

The successful GitHub Actions workflow also generated the `testbed-humble` artifact, containing screenshots and detailed build, localization, navigation, odometry and alignment logs.

Validation run:
https://github.com/ItsVishal5346/level01_ros_assignment/actions/runs/46238095060

The artifact is retained until December 6, 2026.

See `evidence/README.md` for the complete evidence inventory.

## CI testing
The workflow now includes a dedicated `colcon test` phase for `testbed_navigation`, in addition to building the packages and running the integrated Gazebo/RViz navigation demonstration. The updated workflow result will confirm this additional test step.

## Scope
The recorded navigation run verifies one successful clear-space goal. A separate obstacle-course/collision-avoidance trial and a standalone demonstration video are not claimed.
