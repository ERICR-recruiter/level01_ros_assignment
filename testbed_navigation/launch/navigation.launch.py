#!/usr/bin/env python3
"""Stage 3 of 3: the Nav2 navigation servers.

Starts one node per job, all of them lifecycle nodes driven by a single
lifecycle manager (parameters live in config/nav2_params.yaml):

  planner_server     NavFn global planner          action /compute_path_to_pose
  controller_server  DWB local planner             action /follow_path
  behavior_server    spin / backup / wait          recovery actions
  bt_navigator       behavior tree executor        action /navigate_to_pose
  waypoint_follower  multi-goal missions           action /follow_waypoints
  velocity_smoother  acceleration + rate limiting
  collision_monitor  final safety gate (optional)

Velocity route:
  controller + behaviors --/cmd_vel_nav--> velocity_smoother
      --/cmd_vel_smoothed--> collision_monitor --/cmd_vel--> Gazebo diff drive

With ``use_collision_monitor:=false`` the smoother publishes /cmd_vel directly
and the collision monitor is not started at all.

Prerequisites: map_loader.launch.py and localization.launch.py are running.
The global costmap subscribes to /map and needs map->odom from AMCL; until both
exist it keeps the servers in "waiting" rather than crashing.

Run by hand:
    ros2 launch testbed_navigation navigation.launch.py
    ros2 launch testbed_navigation navigation.launch.py use_collision_monitor:=false
"""
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, LogInfo, OpaqueFunction,
                            SetEnvironmentVariable)
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def launch_setup(context, *args, **kwargs):
    params_file = LaunchConfiguration('nav2_params')
    bt_xml = LaunchConfiguration('bt_xml')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')
    log_level = LaunchConfiguration('log_level')
    use_cm = LaunchConfiguration('use_collision_monitor').perform(context).lower() \
        in ('true', '1', 'yes')

    common = [params_file, {'use_sim_time': use_sim_time}]
    ros_args = ['--ros-args', '--log-level', log_level]
    # Where the smoother should deliver: through the monitor, or straight out.
    smoother_out = 'cmd_vel_smoothed' if use_cm else 'cmd_vel'

    nodes = [
        Node(package='nav2_controller', executable='controller_server',
             name='controller_server', output='screen',
             parameters=common, arguments=ros_args,
             # Publish under cmd_vel_nav so the smoother owns the final /cmd_vel.
             remappings=[('cmd_vel', 'cmd_vel_nav')]),
        Node(package='nav2_planner', executable='planner_server',
             name='planner_server', output='screen',
             parameters=common, arguments=ros_args),
        Node(package='nav2_behaviors', executable='behavior_server',
             name='behavior_server', output='screen',
             parameters=common, arguments=ros_args,
             # Recoveries are smoothed and monitored like normal driving.
             remappings=[('cmd_vel', 'cmd_vel_nav')]),
        Node(package='nav2_bt_navigator', executable='bt_navigator',
             name='bt_navigator', output='screen', arguments=ros_args,
             # A package-share path is only resolvable at runtime, so the tree
             # is passed as an override instead of being hard-coded in the YAML.
             parameters=common + [{'default_nav_to_pose_bt_xml': bt_xml}]),
        Node(package='nav2_waypoint_follower', executable='waypoint_follower',
             name='waypoint_follower', output='screen',
             parameters=common, arguments=ros_args),
        Node(package='nav2_velocity_smoother', executable='velocity_smoother',
             name='velocity_smoother', output='screen',
             parameters=common, arguments=ros_args,
             remappings=[('cmd_vel', 'cmd_vel_nav'),
                         ('cmd_vel_smoothed', smoother_out)]),
    ]
    # Activation order is the order of this list; costmaps come up as part of
    # the servers that own them, so the planner/controller must follow.
    lifecycle_nodes = ['controller_server', 'planner_server', 'behavior_server',
                       'bt_navigator', 'waypoint_follower', 'velocity_smoother']

    if use_cm:
        nodes.append(
            Node(package='nav2_collision_monitor', executable='collision_monitor',
                 name='collision_monitor', output='screen',
                 parameters=common, arguments=ros_args))
        lifecycle_nodes.append('collision_monitor')

    nodes.append(
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='lifecycle_manager_navigation', output='screen', arguments=ros_args,
             parameters=[{'use_sim_time': use_sim_time,
                          'autostart': autostart,
                          'node_names': lifecycle_nodes}]))
    return nodes


def generate_launch_description():
    pkg_share = FindPackageShare('testbed_navigation')

    return LaunchDescription([
        # Without this, node output is block-buffered when piped and the
        # terminal looks frozen even though the stack is alive.
        SetEnvironmentVariable('RCUTILS_LOGGING_BUFFERED_STREAM', '1'),
        DeclareLaunchArgument(
            'nav2_params',
            default_value=PathJoinSubstitution([pkg_share, 'config', 'nav2_params.yaml']),
            description='Navigation parameter file'),
        DeclareLaunchArgument(
            'bt_xml',
            default_value=PathJoinSubstitution(
                [pkg_share, 'behavior_trees', 'navigate_to_pose_testbed.xml']),
            description='Behavior tree for the NavigateToPose action'),
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='Take the clock from Gazebo (/clock)'),
        DeclareLaunchArgument(
            'autostart', default_value='true',
            description='Configure and activate every server immediately'),
        DeclareLaunchArgument(
            'use_collision_monitor', default_value='true',
            description='Route /cmd_vel through nav2_collision_monitor'),
        DeclareLaunchArgument(
            'log_level', default_value='info', description='ROS log level'),
        LogInfo(msg='[navigation] requires /map (stage 1) and map->odom (stage 2)'),
        OpaqueFunction(function=launch_setup),
    ])
