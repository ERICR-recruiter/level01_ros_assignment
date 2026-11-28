#!/usr/bin/python3
# -*- coding: utf-8 -*-
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    package_description = "testbed_description"
    testbed_description_dir = get_package_share_directory(package_description)

    # Declare Launch Arguments
    use_sim_time_arg = DeclareLaunchArgument(
        name="use_sim_time",
        default_value="true",
        description="Use simulation (Gazebo) clock if true"
    )

    model_arg = DeclareLaunchArgument(
        name="model",
        default_value=os.path.join(testbed_description_dir, "urdf", "testbed.xacro"),
        description="Absolute path to robot urdf/xacro file"
    )

    rviz_config_arg = DeclareLaunchArgument(
        name="rviz_config",
        default_value=os.path.join(testbed_description_dir, "rviz", "testbed_barebones.rviz"),
        description="Absolute path to rviz config file"
    )

    # Process Xacro into ParameterValue (avoids YAML parsing errors on XML strings in Humble+)
    robot_description = ParameterValue(
        Command(["xacro ", LaunchConfiguration("model")]),
        value_type=str
    )

    # ROBOT STATE PUBLISHER
    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher_node",
        emulate_tty=True,
        parameters=[{
            "use_sim_time": LaunchConfiguration("use_sim_time"),
            "robot_description": robot_description
        }],
        output="screen"
    )

    # JOINT STATE PUBLISHER
    joint_state_publisher_node = Node(
        package="joint_state_publisher",
        executable="joint_state_publisher",
        name="joint_state_publisher",
        parameters=[{
            "use_sim_time": LaunchConfiguration("use_sim_time")
        }],
        output="screen"
    )

    # RVIZ2
    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz_node",
        parameters=[{
            "use_sim_time": LaunchConfiguration("use_sim_time")
        }],
        arguments=["-d", LaunchConfiguration("rviz_config")],
        output="screen"
    )

    return LaunchDescription([
        use_sim_time_arg,
        model_arg,
        rviz_config_arg,
        robot_state_publisher_node,
        joint_state_publisher_node,
        rviz_node,
    ])
