#!/usr/bin/env python3
"""Convenience launcher: the three stages in one command.

This does not use ``nav2_bringup``. It simply includes, in order, the same three
launch files the assignment asks for:

    map_loader.launch.py  ->  localization.launch.py  ->  navigation.launch.py

``localization.launch.py`` is included with ``with_map:=false`` because stage 1
is already included here; leaving it true would start two map_server nodes with
the same name.

Use this when you just want a working stack, and the individual launch files
when you want to inspect each stage.

    ros2 launch testbed_navigation testbed_navigation.launch.py
    ros2 launch testbed_navigation testbed_navigation.launch.py rviz:=false
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, LogInfo
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare('testbed_navigation')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')
    use_cm = LaunchConfiguration('use_collision_monitor')
    log_level = LaunchConfiguration('log_level')

    def include(name, **extra):
        args = {'use_sim_time': use_sim_time, 'autostart': autostart,
                'log_level': log_level}
        args.update(extra)
        return IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution([pkg_share, 'launch', name])),
            launch_arguments=args.items())

    map_loader = include('map_loader.launch.py', map=LaunchConfiguration('map'))
    localization = include('localization.launch.py', with_map='false',
                           amcl_params=LaunchConfiguration('amcl_params'))
    navigation = include('navigation.launch.py',
                         nav2_params=LaunchConfiguration('nav2_params'),
                         use_collision_monitor=use_cm)

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', PathJoinSubstitution([pkg_share, 'rviz', 'navigation.rviz'])],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'map',
            default_value=PathJoinSubstitution(
                [FindPackageShare('testbed_bringup'), 'maps', 'testbed_world.yaml']),
            description='Map YAML passed to stage 1'),
        DeclareLaunchArgument(
            'amcl_params',
            default_value=PathJoinSubstitution([pkg_share, 'config', 'amcl_params.yaml']),
            description='AMCL parameter file passed to stage 2'),
        DeclareLaunchArgument(
            'nav2_params',
            default_value=PathJoinSubstitution([pkg_share, 'config', 'nav2_params.yaml']),
            description='Navigation parameter file passed to stage 3'),
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('autostart', default_value='true'),
        DeclareLaunchArgument('use_collision_monitor', default_value='true'),
        DeclareLaunchArgument('rviz', default_value='true',
                              description='Start RViz with the navigation layout'),
        DeclareLaunchArgument('log_level', default_value='info'),
        LogInfo(msg='[testbed_navigation] map -> localization -> navigation'),
        map_loader,
        localization,
        navigation,
        rviz,
    ])
