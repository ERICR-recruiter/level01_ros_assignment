#!/usr/bin/env python3
"""One-shot simulation bring-up: Gazebo + robot_state_publisher + spawn + RViz.

Navigation is deliberately not started here; run the three stages in
testbed_navigation one at a time (map, localization, navigation) so each can be
debugged on its own.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_testbed_gazebo = get_package_share_directory("testbed_gazebo")
    pkg_testbed_description = get_package_share_directory("testbed_description")

    world = LaunchConfiguration("world")
    rviz = LaunchConfiguration("rviz")
    spawn_y = LaunchConfiguration("spawn_y")

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_testbed_gazebo, "launch", "spawn_playground.launch.py"),
        ),
        launch_arguments={"world": world}.items(),
    )

    state_pub = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                pkg_testbed_description, "launch", "robot_description.launch.py"),
        ),
    )

    spawn = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_testbed_gazebo, "launch", "spawn_testbed.launch.py"),
        ),
        launch_arguments={"y": spawn_y}.items(),
    )

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz_node",
        parameters=[{"use_sim_time": True}],
        arguments=["-d", os.path.join(
            pkg_testbed_description, "rviz", "full_bringup.rviz")],
        condition=IfCondition(rviz),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            "world",
            default_value=os.path.join(
                pkg_testbed_gazebo, "worlds", "testbed_playground.world"),
            description="Absolute path to the SDF world file"),
        DeclareLaunchArgument("rviz", default_value="true",
                              description="Start RViz with the bring-up layout"),
        DeclareLaunchArgument("spawn_y", default_value="5.0",
                              description="Spawn y in the Gazebo world frame"),
        state_pub,
        gazebo,
        spawn,
        rviz_node,
    ])
