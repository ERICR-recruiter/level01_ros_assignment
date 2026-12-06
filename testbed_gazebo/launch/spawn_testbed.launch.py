#!/usr/bin/python3
# -*- coding: utf-8 -*-
import os
from pathlib import Path
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Position and orientation
    position = [0.0, 5.0, 0.0]
    orientation = [0.0, 0.0, 0.0]
    robot_base_name = "testbed"

    testbed_description_dir = get_package_share_directory("testbed_description")
    description_install_dir = get_package_prefix("testbed_description")
    pkg_testbed_gazebo = get_package_share_directory("testbed_gazebo")
    pkg_ros_gz_sim = get_package_share_directory("ros_gz_sim")

    # Resource & plugin paths (matches Classic's GAZEBO_MODEL_PATH and GAZEBO_PLUGIN_PATH)
    description_share_parent = str(Path(testbed_description_dir).parent.resolve())
    gazebo_models_path = os.path.join(pkg_testbed_gazebo, "models")
    resource_paths = f"{description_share_parent}:{gazebo_models_path}"

    gz_resource_path = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=resource_paths
    )
    ign_resource_path = SetEnvironmentVariable(
        name="IGN_GAZEBO_RESOURCE_PATH",
        value=resource_paths
    )
    ign_plugin_path = SetEnvironmentVariable(
        name="IGN_GAZEBO_SYSTEM_PLUGIN_PATH",
        value=os.path.join(description_install_dir, "lib")
    )

    # Declare world argument so parent launch files can override it if needed
    world_arg = DeclareLaunchArgument(
        "world",
        default_value=os.path.join(pkg_testbed_gazebo, "worlds", "testbed_playground.world"),
        description="SDF world file"
    )

    # Launch Ignition Gazebo with the world
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={
            "gz_args": ["-v 4 -r ", LaunchConfiguration("world")]
        }.items()
    )

    # Spawn robot using the /robot_description topic published by your description launch file
    gz_spawn_entity = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-topic", "robot_description",
            "-name", robot_base_name,
            "-x", str(position[0]),
            "-y", str(position[1]),
            "-z", str(position[2]),
            "-R", str(orientation[0]),
            "-P", str(orientation[1]),
            "-Y", str(orientation[2]),
        ]
    )

    # Bridge Ignition topics to ROS 2 (replicates Gazebo Classic ROS plugins)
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
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
        ],
        output="screen"
    )

    return LaunchDescription([
        gz_resource_path,
        ign_resource_path,
        ign_plugin_path,
        world_arg,
        gazebo,
        gz_spawn_entity,
        gz_ros2_bridge,
    ])
