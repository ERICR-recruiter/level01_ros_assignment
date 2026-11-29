#!/usr/bin/python3
# -*- coding: utf-8 -*-
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_prefix


def generate_launch_description():

    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    pkg_testbed_gazebo = get_package_share_directory('testbed_gazebo')

    install_dir = get_package_prefix('testbed_description')
    model_paths = [os.path.join(install_dir, 'share'), os.path.join(pkg_testbed_gazebo, 'models')]
    if 'GAZEBO_MODEL_PATH' in os.environ:
        model_paths.insert(0, os.environ['GAZEBO_MODEL_PATH'])
    os.environ['GAZEBO_MODEL_PATH'] = os.pathsep.join(model_paths)

    plugin_paths = [os.path.join(install_dir, 'lib')]
    if 'GAZEBO_PLUGIN_PATH' in os.environ:
        plugin_paths.insert(0, os.environ['GAZEBO_PLUGIN_PATH'])
    os.environ['GAZEBO_PLUGIN_PATH'] = os.pathsep.join(plugin_paths)

    print("GAZEBO MODELS PATH=="+str(os.environ["GAZEBO_MODEL_PATH"]))
    print("GAZEBO PLUGINS PATH=="+str(os.environ["GAZEBO_PLUGIN_PATH"]))

    # Gazebo launch
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gazebo.launch.py'),
        ),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(pkg_testbed_gazebo, 'worlds', 'testbed_playground.world'),
            description='SDF world file'),
        gazebo,
    ])
