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
The successful run uploaded a `testbed-humble` artifact containing six genuine screenshots plus build, map, AMCL, TF, Gazebo, odometry, navigation, and scan-alignment logs. Download it from the Actions run linked above. The artifact is retained until 2026-12-06. The artifact files are not yet committed as individual image files in this branch; `evidence/README.md` documents the artifact and its contents.

## Scope
This run verifies one successful clear-space navigation goal. A separate obstacle-course/collision-avoidance trial and a standalone demonstration video are not claimed.
