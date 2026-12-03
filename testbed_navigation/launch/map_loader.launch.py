#!/usr/bin/env python3
"""Stage 1 of 3: publish the static occupancy grid.

Brings up two nodes and nothing else:

  * ``map_server``            -- reads the map YAML + PGM and serves /map
  * ``lifecycle_manager_map`` -- configures and activates map_server

``map_server`` is a lifecycle node, so it stays unconfigured (and silent) until
a lifecycle manager walks it through ``configure`` -> ``activate``. That is the
whole reason this file exists as a separate stage: you can start it, look at
/map in RViz, and only then move on to localization.

Run by hand:
    ros2 launch testbed_navigation map_loader.launch.py
    ros2 launch testbed_navigation map_loader.launch.py map:=/abs/other_map.yaml
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    map_yaml = LaunchConfiguration('map')
    params_file = LaunchConfiguration('map_params')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')

    # The map lives in testbed_bringup because that package already owns the
    # simulated world the grid was built from; keeping one copy avoids the two
    # drifting apart.
    default_map = PathJoinSubstitution(
        [FindPackageShare('testbed_bringup'), 'maps', 'testbed_world.yaml'])
    default_params = PathJoinSubstitution(
        [FindPackageShare('testbed_navigation'), 'config', 'map_server_params.yaml'])

    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        # Later entries win, so the launch argument overrides yaml_filename
        # from the parameter file.
        parameters=[params_file, {'yaml_filename': map_yaml,
                                  'use_sim_time': use_sim_time}],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
    )

    lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_map',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time,
                     'autostart': autostart,
                     'node_names': ['map_server']}],
        # A short bond timeout means a crashed map_server fails loudly here
        # instead of leaving the stack half-alive.
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'map', default_value=default_map,
            description='Absolute path to the map YAML file'),
        DeclareLaunchArgument(
            'map_params', default_value=default_params,
            description='map_server parameter file'),
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='Take the clock from Gazebo (/clock)'),
        DeclareLaunchArgument(
            'autostart', default_value='true',
            description='Configure and activate map_server immediately'),
        DeclareLaunchArgument(
            'log_level', default_value='info', description='ROS log level'),
        LogInfo(msg=['[map_loader] map: ', map_yaml]),
        map_server,
        lifecycle_manager,
    ])
