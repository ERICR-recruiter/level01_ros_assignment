#!/usr/bin/python3
# -*- coding: utf-8 -*-
import random
from launch_ros.actions import Node
from launch import LaunchDescription

# New imports
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable, IncludeLaunchDescription
import os
from ament_index_python.packages import get_package_share_directory
from pathlib import Path
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.parameter_descriptions import ParameterValue
from launch.substitutions import Command, LaunchConfiguration

# this is the function launch  system will look for
def generate_launch_description():


    # Position and orientation
    # [X, Y, Z]
    position = [0.0, 5.0, 0.0]
    # [Roll, Pitch, Yaw]
    orientation = [0.0, 0.0, 0.0]
    # Base Name or robot
    robot_base_name = "testbed"

    testbed_description_dir = get_package_share_directory("testbed_description")
    gazebo_world = get_package_share_directory("testbed_gazebo")
    world_path = os.path.join(gazebo_world, "worlds", "testbed_playground.world")
    rviz_config_path = os.path.join(testbed_description_dir, "rviz", "full_bringup.rviz")

    model_arg = DeclareLaunchArgument(
        name="model",
        default_value = os.path.join(testbed_description_dir,"urdf", "testbed.xacro"),
        description="Absolute path to robot urdf file"
    )

    robot_description = ParameterValue(
        Command(["xacro ", LaunchConfiguration("model")]),
        value_type=str
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"robot_description": robot_description}]
    )

    gazebo_resource_path = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=[
            str(Path(testbed_description_dir).parent.resolve())
        ]
    )

    gazebo = IncludeLaunchDescription(PythonLaunchDescriptionSource([
        os.path.join(
            get_package_share_directory("ros_gz_sim"), "launch"), "/gz_sim.launch.py"]),
        launch_arguments=[
            ("gz_args", [" -v 4", " -r ", world_path])
        ]
    )

    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=["-topic", "robot_description",
                   "-name", "testbed",
                   "-x", str(position[0]),
            "-y", str(position[1]),
            "-z", str(position[2]),
            "-R", str(orientation[0]),
            "-P", str(orientation[1]),
            "-Y", str(orientation[2])
        ]
    )

    gz_ros2_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/imu@sensor_msgs/msg/Imu[gz.msgs.IMU",
            "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
            "/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
            "/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry",
            "/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
            "/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"
        ]
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", rviz_config_path]
    )
 

    # create and return launch description object
    return LaunchDescription(
        [
            model_arg,
            robot_state_publisher,
            gazebo_resource_path,
            gazebo,
            gz_spawn_entity,
            gz_ros2_bridge,
            rviz_node
        ]
    )
