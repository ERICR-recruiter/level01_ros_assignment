# Testbed Navigation

## Startup
```bash
cd ~/level01_ros_assignment
colcon build
source install/setup.bash
ros2 launch testbed_gazebo testbed_world.launch.py
```

```bash
ros2 launch testbed_navigation navigation.launch.py
```

## Challenges Faced and Bugs Fixed
1. I was using ubuntu 24.04 dual booting with ros2 jazzy and gazebo harmonic.
i did not want to  install ubuntu 22 for ros2 humble again. so i used
docker image of ros2 humble paired with rocker for brigding docker to 
my monitor for the development.

2. /home/milon/level01_ros_assignment/testbed_description/CMakeLists.txt did not have () in the last line where ament_package
was present which threy synax error. so added brackets.

3. In the testbed_bringup cmake the maps was not loaded into install directory
using cmake so added the maps directory in the install command.

4. Corrected the wrong path mentioned in the testbed_world.yaml to testbed_world.pgm.

5. Rviz has trouble displaying the amcl map durability policy was volatile so i set it to transient_local.

6. The given maximum for the lidar of 1.5 meter was too low for the amcl to see the bigger picture of the room and localize.
so i have increase the max range to a reasonable value of 12 m so that the amcl can better estimate the position use ample lidar
features.

7. The inital value given for the MPPI controller server's max x velocity of 0.35 was too low so, increased to 0.5. 


