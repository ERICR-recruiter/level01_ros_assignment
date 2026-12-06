#!/usr/bin/env python3
"""Publish the Testbed-T1.0.0 URDF on /robot_description and /tf_static."""

from launch import LaunchDescription
from launch.substitutions import Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    robot_description_content = Command([
        PathJoinSubstitution([FindExecutable(name="xacro")]),
        " ",
        PathJoinSubstitution([
            FindPackageShare("testbed_description"),
            "urdf",
            "testbed.xacro",
        ]),
    ])

    # use_sim_time is not optional here: without it robot_state_publisher stamps
    # every transform with wall-clock time, Gazebo publishes /clock, and the two
    # clocks never agree, so AMCL silently rejects the whole TF tree.
    #
    # ParameterValue(..., value_type=str) keeps the xacro output a string. Passed
    # as a bare Command it is parsed as YAML, and a URDF whose first token happens
    # to look like a number or bool fails to load.
    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[{
            "use_sim_time": True,
            "robot_description": ParameterValue(
                robot_description_content, value_type=str),
        }],
    )

    return LaunchDescription([robot_state_publisher])
