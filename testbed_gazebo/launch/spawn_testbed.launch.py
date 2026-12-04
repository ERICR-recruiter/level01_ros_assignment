#!/usr/bin/env python3
"""Insert the Testbed-T1.0.0 model into a running Gazebo instance."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Default spawn pose is the free area the provided map was built around. It
    # is a launch argument rather than a constant so that a goal can be tested
    # from a different room without editing the file.
    x = LaunchConfiguration("x")
    y = LaunchConfiguration("y")
    z = LaunchConfiguration("z")
    yaw = LaunchConfiguration("yaw")

    spawn_robot = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        name="spawn_entity",
        output="screen",
        # spawn_entity.py blocks on the /spawn_entity service, so it is safe to
        # start alongside gazebo.launch.py instead of racing it. -timeout bounds
        # the wait so a broken Gazebo fails loudly instead of hanging.
        arguments=[
            "-entity", "testbed",
            "-topic", "/robot_description",
            "-x", x, "-y", y, "-z", z, "-Y", yaw,
            "-timeout", "120.0",
        ],
    )

    return LaunchDescription([
        DeclareLaunchArgument("x", default_value="0.0",
                              description="Spawn x in the Gazebo world frame"),
        DeclareLaunchArgument("y", default_value="5.0",
                              description="Spawn y in the Gazebo world frame"),
        DeclareLaunchArgument("z", default_value="0.0",
                              description="Spawn z in the Gazebo world frame"),
        DeclareLaunchArgument("yaw", default_value="0.0",
                              description="Spawn yaw in radians"),
        spawn_robot,
    ])
