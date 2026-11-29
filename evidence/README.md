# Demonstration Evidence

## ROS 2 Humble Validation

Successful GitHub Actions run:
https://github.com/ItsVishal5346/level01_ros_assignment/actions/runs/46238095060

Environment: Ubuntu 22.04, ROS 2 Humble, Gazebo Classic and RViz2.

### Verified Results

- All four ROS 2 packages built successfully.
- Map-server integration test passed.
- Gazebo and RViz launched successfully.
- AMCL localization and Nav2 servers activated.
- NavigateToPose returned SUCCEEDED.
- Navigation goal: (1.00, 5.00) in the map frame.
- Measured robot displacement: approximately 0.853 metres.
- 98.94% of 189 final laser hits were within 0.20 metres of mapped walls.

## Screenshots

1. [Gazebo Simulation](screenshots/01-gazebo.png)
2. [Map Visualization](screenshots/02-map.png)
3. [AMCL Localization](screenshots/03-localization.png)
4. [Navigation Goal](screenshots/04-goal.png)
5. [Robot Movement](screenshots/05-motion.png)
6. [Navigation Result](screenshots/06-result.png)

## Limitations

The demonstrated trial covers one successful clear-space navigation goal. A separate obstacle-course collision-avoidance test and standalone demonstration video are not claimed.
