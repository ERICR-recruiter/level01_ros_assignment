# Level 1: ROS2 Navigation Assignment - Moksh Dandotiya

## Implementation summary

![Autonomous Gazebo + RViz Navigation Demo](testbed_navigation/docs/evidence/demo.gif)

> **Full Video Capture:** Watch [testbed_navigation/docs/evidence/demo.mp4](testbed_navigation/docs/evidence/demo.mp4) (`1280x720`, `78.0 s`, H.264) showing Gazebo Classic 11 + RViz + terminal output across all three modular stages (`map_loader` -> `localization` -> `navigation`) and all 6 autonomous tour goals (`6/6` reached). Raw `send_goals.py` log: [tour-results.txt](testbed_navigation/docs/evidence/tour-results.txt).

### Verified Highlights

| Metric / Check | Measured Result | Reference |
| --- | --- | --- |
| **6-Goal `DEFAULT_TOUR` (`collision_monitor` active)** | **`6/6` reached** in **`440.5 s`** (`90.60 m` path, `7` recoveries) | [tour-results.txt](testbed_navigation/docs/evidence/tour-results.txt) |
| **Goal Accuracy (Final Pose Error)** | Max XY error **`0.098 m`**, Max yaw error **`0.099 rad`** | [testbed_navigation/README.md §8](testbed_navigation/README.md#8-results) |
| **AMCL Offset Recovery** | `(0.50, 5.30, 0.35 rad)` -> `(2.00, 5.00, 0.00)` in **`11.5 s`** (`0` recoveries, `0.098 m` XY err) | [ENGINEERING_NOTES.md §6](testbed_navigation/docs/ENGINEERING_NOTES.md) |
| **Starter Code Bugs Resolved** | **`17` bugs + `3` hardening + `3` design fixes** (`URDF`, `xacro`, Gazebo plugins, lidar, CMake, `.vscode`) | [bugs_and_fixes.txt](bugs_and_fixes.txt) |
| **Automated Verification (`colcon test` + CI)** | **`45/45` passed** (`41` static geometry/BT/packaging + `2` runtime ROS 2 + `2` CTest) | [.github/workflows/ci.yml](.github/workflows/ci.yml) |

### 6-Goal Tour Breakdown

```text
#   goal (x, y, yaw)     ok   time s travel m recoveries err xy m err yaw
1   (0.00,-5.14,0.00)    yes     63.3    12.78         0    0.081   0.089
2   (9.00,-8.64,1.57)    yes     57.2    12.55         3    0.057   0.098
3   (-9.00,-8.64,-1.57)  yes    117.5    23.13         3    0.085   0.095
4   (-9.00,1.36,0.00)    yes     81.1    12.90         1    0.091   0.093
5   (9.00,8.86,0.00)     yes     77.0    19.58         0    0.098   0.099
6   (0.00,5.00,3.14)     yes     44.4     9.66         0    0.089   0.097

6/6 goals reached, 440.5 s total
```

### Stage-by-Stage Visual Evidence

| Stage | Description | Capture |
| --- | --- | --- |
| Spawn | Gazebo Classic 11 + RViz `/scan` & `/odom` | [00-gazebo-spawn.png](testbed_navigation/docs/evidence/00-gazebo-spawn.png) |
| Stage 1 | `map_loader.launch.py` — `/map` (`405x400 @ 0.05 m`) | [01-map.png](testbed_navigation/docs/evidence/01-map.png) |
| Stage 2 | `localization.launch.py` — `/amcl` + `map -> odom -> base_footprint` | [02-localization.png](testbed_navigation/docs/evidence/02-localization.png) |
| Stage 3 | `navigation.launch.py` — NavFn path, DWB local plan, costmaps, `collision_monitor` | [03-navigation-single-goal.png](testbed_navigation/docs/evidence/03-navigation-single-goal.png) |
| Tour Complete | Full 6-goal summary table (`6/6 reached`, `440.5 s`) | [04-tour.png](testbed_navigation/docs/evidence/04-tour.png) |

### Deliverable Mapping & Submitted Repository Layout

Every deliverable requested in §7 below is present in its exact expected location:

- **Bug report outside `testbed_navigation/`:** [bugs_and_fixes.txt](bugs_and_fixes.txt)
- **Modular launch files (no `nav2_bringup`):** [map_loader.launch.py](testbed_navigation/launch/map_loader.launch.py), [localization.launch.py](testbed_navigation/launch/localization.launch.py), [navigation.launch.py](testbed_navigation/launch/navigation.launch.py) (plus wrapper [testbed_navigation.launch.py](testbed_navigation/launch/testbed_navigation.launch.py))
- **Parameter files:** [map_server_params.yaml](testbed_navigation/config/map_server_params.yaml), [amcl_params.yaml](testbed_navigation/config/amcl_params.yaml), [nav2_params.yaml](testbed_navigation/config/nav2_params.yaml)
- **Approach, derivations & challenges:** [testbed_navigation/README.md](testbed_navigation/README.md), [ENGINEERING_NOTES.md](testbed_navigation/docs/ENGINEERING_NOTES.md), [RUN_AND_CAPTURE.md](testbed_navigation/docs/RUN_AND_CAPTURE.md)
- **Video & screenshots:** [testbed_navigation/docs/evidence/](testbed_navigation/docs/evidence/) (`demo.mp4`, `demo.gif`, `00`–`04` PNGs, `tour-results.txt`)

```text
level01_ros_assignment/
├── .github/workflows/ci.yml              # Static geometry, BT, and packaging CI
├── bugs_and_fixes.txt                    # 17 starter bugs + hardening & design fixes
├── help.md
├── README.md                             # Results summary, video/evidence & assignment spec
├── testbed_bringup/                      # Fixed map YAML, CMakeLists & bringup launch
├── testbed_description/                  # Fixed URDF/xacro, Gazebo plugins, wheel/lidar geometry
├── testbed_gazebo/                       # Fixed world/spawn launches & CMakeLists
└── testbed_navigation/                   # New modular Nav2 package (no nav2_bringup)
    ├── README.md                         # Architecture, stage commands & full results
    ├── CMakeLists.txt
    ├── package.xml
    ├── behavior_trees/navigate_to_pose_testbed.xml
    ├── config/{map_server_params,amcl_params,nav2_params}.yaml
    ├── docs/
    │   ├── ENGINEERING_NOTES.md
    │   ├── RUN_AND_CAPTURE.md
    │   └── evidence/{demo.mp4,demo.gif,00..04*.png,tour-results.txt}
    ├── launch/{map_loader,localization,navigation,testbed_navigation}.launch.py
    ├── rviz/navigation.rviz
    ├── scripts/send_goals.py
    └── test/{static,runtime}/
```

Everything below this note is the assignment text as provided and has not been
edited.

## Overview
At ERIC Robotics, we’re big believers in building software with modularity. The nav2 stack reflects this perfectly with flexible, plugin-based framework, allowing you to pick and choose which pieces you need and run them independently. In this assignment, you’ll walk through the navigation workflow step by step—manually creating and calling actions—to bring an autonomous robot to life.

**Here’s what to do:**
1. We have shared some starter code for the 'Testbed-T1.0.0', a simple open-source robot developed by the team here at ERIC Robotics. **Please note that there are some bugs intentionally left in the starter code that you will need to identify and fix. You also need to make a text file listing the bugs you were able to identify and how did you fix them and add that file in the root directory outside the navigation package** Your task is to develop a new ROS2 package called `testbed_navigation` to manage the navigation workflow for this robot.
2. However, rather than simply calling `nav2_bringup`, in this assignment you will manually build the required action components (i.e., using the `map_server`, `amcl`, `planner` plugins, and `bt_` plugins) to run ros2 navigation, by working directly with the respective `nav2` plugins.
3. i.e., In the `testbed_navigation` package, write individual launch files to load a map, perform localization, and navigate using the plugins provided by `nav2`.
4. Document your process so we can see how you tackled the task.

This assignment gives you hands-on experience with ROS2’s navigation plugins, while showcasing your ability to design modular and effective robotics solutions.

### Deadline & submissions
1. Four days (96 hrs) from the moment you accept the assignment.
2. All applicants should fork the repository for the assignment. To submit your code, after completion create a Pull Request (PR) back to the `main` branch. You can commit any number of times to your fork before your deadline.

## Repository Structure

```
ros_nav2_assignment/
├── testbed_description/
│   ├── launch/            # Launch the full base simulation
│   ├── meshes/
│   ├── rviz/            # RVIZ configuration files
│   └── urdf/            # URDF files for Testbed-T1.0.0
├── testbed_gazebo/
│   ├── worlds/            # Simulation world files
│   ├── launch/            # Launch files for Gazebo
│   └── models/            # Misc. Gazebo model files
├── testbed_bringup/
│   ├── launch/            # Launch file for bringing up the robot
│   └── maps/              # Predefined map of the test environment
├── help.md                # Guidelines and FAQs
└── README.md              # Instructions for the assignment
```

## Assignment Objective
Your goals are to:
1. Learn how to configure and use ROS2 `nav2` plugins in independent files.
2. Set up manual map loading and localization for the given simulation environment.
3. Implement the required navigation plugins to handle robot navigation in the `testbed_navigation` package. Only basic navigational functionality is expected in this assignment, so choose your plugins accordingly.

## Requirements

To get started, you’ll need:
- ROS2 Humble installed. (Install from [Humble Installation](https://docs.ros.org/en/humble/Installation.html)) (You will need Ubuntu 22.04/Windows 10 for this. More in the help section.)
- Gazebo simulator (version 11.10.2 is compatible with ROS2 Humble) (Install from [Gazebo Installation](https://classic.gazebosim.org/tutorials?tut=install_ubuntu)) and Rviz simulator.
- Basic to intermediate knowledge of ROS2 navigation concepts.
- Familiarity with creating and managing ROS2 packages, actions, and parameter files.
- The reference documentation for the `nav2` stack is going to be your best friend for this assignment: [Nav2 Documentation](https://navigation.ros.org/).

## Instructions

### 1. Setting Up the Repository
1. Create your workspace:
    ```bash
    mkdir -p ~/assignment_ws/src
    ```
2. Fork this repository to your GitHub account, then clone your fork:
   ```bash
   cd ~/assignment_ws/src
   git clone <your-fork-url>
   ```
2. Build the workspace:
   ```bash
   cd ~/assignment_ws/
   colcon build
   source install/setup.bash
   ```

### 2. Launching the Simulation Environment
1. Start the full simulation using:
   ```bash
   ros2 launch testbed_bringup testbed_full_bringup.launch.py
   ```
   This brings up the testbed environment in Gazebo and Rviz.

### 3. Creating the `testbed_navigation` Package
1. In your workspace, create a new package:
   ```bash
   ros2 pkg create testbed_navigation --build-type ament_cmake
   ```
2. Set up the necessary directories for parameters, launch files, and scripts.
3. Write proper build commands in CMakeLists.txt for your navigation package.

### 4. Map Loading
1. Use the map provided in `testbed_bringup/maps/testbed_world.yaml`.
2. Write actions in the launch file `testbed_navigation/launch/map_loader.launch.py` to load the map using the `map_server` plugin.
3. Test and confirm that the map is loaded correctly in Rviz.

### 5. Localization
1. Implement localization with the AMCL plugin:
   - Write a parameter file for AMCL in `testbed_navigation/config/amcl_params.yaml`.
   - Create actions in the launch file `testbed_navigation/launch/localization.launch.py` to run AMCL.
   - Verify that the robot can localize itself in the simulated environment using Rviz.

### 6. Navigation
1. Set up navigation using `nav2` plugins:
   - Configure parameter files for the global and local planners, behaviour tree plugins and any other nav2 plugin you want to use, like 'collision_monitor' or 'velocity_smoother', in `testbed_navigation/config/nav2_params.yaml`.
   - Write actions in the launch file `testbed_navigation/launch/navigation.launch.py` to bring up the navigation workflow.
2. Test the navigation setup by sending goals to the robot and observing its behavior.

### 7. Deliverables
1. Submit your completed `testbed_navigation` package with:
   - Parameter files for map loading, localization, and navigation.
   - Launch files for each component.
   - A `README.md` describing your approach and any challenges you faced.
2. Provide a short video or screenshots showing your robot performing localization and navigation.

### 8. Evaluation Criteria
We’ll be looking for:
- A functional manual navigation setup.
- Clear, well-structured parameter files and launch files.
- A modular, well-documented implementation.
- Successful localization and navigation in the simulation.

## Notes
- You’re welcome to modify the robot description or simulation setup to better suit your implementation.
- Thorough testing is encouraged to ensure everything works as expected.
- If you have questions, check out the help section and don’t hesitate to reach out to us.
- Lastly, we encourage you to share your code for review—even if it’s still a work in progress.
---

We’re excited to see how you approach this task. Good luck, and happy coding! :)

## Contact Info 
 - Name: Moksh Dandotiya
 - Contact number: +917049487626
 - Email Address: mokshdandotiya@gmail.com
