#!/usr/bin/env python3
"""Stage 2 of 3: localize the robot on the map with AMCL.

Brings up:

  * ``amcl``                       -- publishes map->odom, /amcl_pose, /particle_cloud
  * ``lifecycle_manager_localization`` -- configures and activates amcl

AMCL needs /map, /scan and odom->base_footprint. The map comes from stage 1 and
the other two come from Gazebo, so by default this file does *not* start the map
itself -- start map_loader.launch.py first. ``with_map:=true`` folds stage 1 in
for a shorter command line; keep it false when you run the stages by hand,
otherwise two map_servers would fight over the node name.

AMCL tolerates a missing map: until /map arrives it logs "Waiting for map...."
and skips scan processing, so ordering the two terminals is not critical.

Run by hand:
    ros2 launch testbed_navigation localization.launch.py
    ros2 launch testbed_navigation localization.launch.py with_map:=true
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

    params_file = LaunchConfiguration('amcl_params')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')
    with_map = LaunchConfiguration('with_map')

    map_loader = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([pkg_share, 'launch', 'map_loader.launch.py'])),
        # Pass the same clock and lifecycle settings down so both stages agree.
        launch_arguments={'use_sim_time': use_sim_time,
                          'autostart': autostart,
                          'log_level': LaunchConfiguration('log_level')}.items(),
        condition=IfCondition(with_map),
    )

    amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[params_file, {'use_sim_time': use_sim_time}],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
    )

    lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time,
                     'autostart': autostart,
                     'node_names': ['amcl']}],
        arguments=['--ros-args', '--log-level', LaunchConfiguration('log_level')],
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'amcl_params',
            default_value=PathJoinSubstitution([pkg_share, 'config', 'amcl_params.yaml']),
            description='AMCL parameter file'),
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='Take the clock from Gazebo (/clock)'),
        DeclareLaunchArgument(
            'autostart', default_value='true',
            description='Configure and activate amcl immediately'),
        DeclareLaunchArgument(
            'with_map', default_value='false',
            description='Also start map_loader.launch.py (stage 1)'),
        DeclareLaunchArgument(
            'log_level', default_value='info', description='ROS log level'),
        LogInfo(msg='[localization] AMCL starts from the spawn pose (0.0, 5.0, yaw 0.0)'),
        map_loader,
        amcl,
        lifecycle_manager,
    ])
