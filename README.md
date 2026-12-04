# ROS2 Nav2 Manual Navigation Assignment

**Author:** Vansh Bhardwaj

---

## Overview

This project implements a manual Nav2 navigation pipeline for the Testbed-T1.0.0 robot provided by ERIC Robotics.

Instead of relying on `nav2_bringup`, the navigation stack is configured and launched modularly using individual Nav2 components, including `map_server`, `amcl`, `planner_server`, `controller_server`, and `bt_navigator`.

The objective was to understand and implement the navigation workflow by configuring the required plugins independently.

---

## Repository Structure

```text
testbed_navigation/
├── launch/
│   ├── map_loader.launch.py
│   ├── localization.launch.py
│   └── navigation.launch.py
├── config/
│   ├── amcl_params.yaml
│   └── nav2_params.yaml
├── rviz/
│   └── map_view.rviz
├── CMakeLists.txt
├── package.xml
└── README.md
```

---

## Navigation Pipeline

```text
Map Server → AMCL → Planner Server
                         ↓
                    BT Navigator
                         ↓
                  Controller Server
                         ↓
                      /cmd_vel
```

---

## Implementation Details

### 1. Map Loading

- Used the `map_server` plugin to load the pre-built map.
- Map source: `testbed_bringup/maps/testbed_world.yaml`.
- Configured the map server lifecycle using a lifecycle manager.
- Verified map loading and visualization in RViz.

### 2. Localization

- Implemented localization using the AMCL plugin.
- Configured particle filter and laser model parameters in `config/amcl_params.yaml`.
- Used `/scan` for laser-based localization.
- Used odometry and TF data to estimate the robot's pose relative to the map.
- Published the `map → odom` transform through AMCL.
- Initialized the robot's pose using the **2D Pose Estimate** tool in RViz.

### 3. Navigation

Configured and launched the following Nav2 components:

- `planner_server` — generates global paths.
- `controller_server` — computes velocity commands to follow the planned path.
- `bt_navigator` — manages navigation execution through behavior trees.
- Global and local costmaps — maintain obstacle and environmental information for planning and control.

Navigation goals are sent through Nav2's navigation action interface, while the controller publishes velocity commands to `/cmd_vel`.

---

## How to Run

### 1. Build the workspace

```bash
colcon build
source install/setup.bash
```

### 2. Launch the simulation

```bash
ros2 launch testbed_bringup testbed_full_bringup.launch.py
```

### 3. Load the map

```bash
ros2 launch testbed_navigation map_loader.launch.py
```

### 4. Start localization

```bash
ros2 launch testbed_navigation localization.launch.py
```

### 5. Start navigation

```bash
ros2 launch testbed_navigation navigation.launch.py
```

---

## Usage

1. Open RViz and set the **Fixed Frame** to `map`.
2. Use **2D Pose Estimate** to initialize the robot's position.
3. Allow AMCL to converge on the robot's estimated pose.
4. Use **2D Goal Pose** to send a navigation goal.
5. Observe the global path, local costmap, and robot movement.

---

## Results

- Successfully loaded and visualized the environment map.
- Established AMCL-based localization in the simulated environment.
- Generated global paths using `planner_server`.
- Executed autonomous navigation goals using the Nav2 navigation pipeline.

---

## Challenges Faced

- **Incorrect map image path:** The map YAML referenced an incorrect image filename. Corrected the path to `testbed_world.pgm`.
- **Insufficient LiDAR range:** The Gazebo LiDAR maximum range was initially set to `1.5 m`. Increased it to `8.0 m` to provide a more useful sensing range for the simulated environment.
- **Package installation:** The `maps` directory was missing from the `install(DIRECTORY ...)` rule in `testbed_bringup/CMakeLists.txt`. Added it so map resources are available after installation.
- **Build configuration:** Corrected the missing parentheses in the `ament_package()` invocation in `testbed_description/CMakeLists.txt`.

---

## Learnings

- Understanding Nav2's modular, plugin-based architecture.
- Configuring and launching localization and navigation components independently.
- Understanding the relationship between AMCL, odometry, and the TF tree.
- Configuring costmaps and laser sensor parameters for navigation.
- Debugging ROS 2 package build, installation, and simulation configuration issues.

---

## Demo

[Watch the navigation demonstration](https://drive.google.com/file/d/18A6Jn97HskTJa7aNKa-3K4DI6nwH9zuU/view?usp=sharing)

---

## Contact Info

- **Name:** Vansh Bhardwaj
- **Contact:** +91 7042383345
- **Email:** Vanshbhardwaj733@gmail.com