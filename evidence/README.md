# Demonstration evidence

## Verified ROS 2 Humble run

- Workflow: [Testbed Humble validation, run #46238095060](https://github.com/ItsVishal5346/level01_ros_assignment/actions/runs/46238095060)
- Tested commit: `9f48ad04b345d238b92a61dd75d4e3a11436bac2`
- Environment: Ubuntu 22.04, ROS 2 Humble, Gazebo Classic and RViz2 in GitHub Actions
- Result: all four packages built; map-server integration test and live simulation/navigation job passed
- Navigation action: `/navigate_to_pose`, goal (1.00 m, 5.00 m) in the `map` frame; final action result `SUCCEEDED`
- Measured movement: approximately 0.853 m in both Gazebo pose and ROS odometry
- Laser/map alignment: 189 final scan hits; 98.94% were within 0.20 m of mapped walls; median wall distance 0.0296 m

## Screenshots and raw logs

The successful workflow uploaded a genuine `testbed-humble` artifact containing six screenshots and the build, map, AMCL, TF, Gazebo, odometry, navigation and alignment logs.

Download it from the [successful Actions run](https://github.com/ItsVishal5346/level01_ros_assignment/actions/runs/46238095060), under **Artifacts → testbed-humble**. The artifact is retained by GitHub until 2026-12-06. It is not yet checked into this repository; download and commit the six PNGs here if permanent in-repository image links are required.

The six captured images are:
- `01-gazebo.png` — Gazebo simulation and Testbed robot
- `02-map.png` — RViz map display
- `03-localization.png` — AMCL localization and scan/map alignment
- `04-goal.png` — navigation goal and planned route
- `05-motion.png` — robot motion during navigation
- `06-result.png` — final navigation result

The artifact also contains `build.log`, `map.log`, `amcl.log`, `navigation.log`, `goal.log`, `frames.log`, initial/final Gazebo and odometry readings, `actions.txt`, `velocity.txt`, and the initial/final alignment JSON.

## Scope and limitations

The recorded trial demonstrates one successful goal in clear space. A separate obstacle-course/collision-avoidance trial and a standalone demonstration video are not claimed as verified.
