#!/usr/bin/python3
# -*- coding: utf-8 -*-
import os
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():

    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    pkg_testbed_gazebo = get_package_share_directory('testbed_gazebo')

    # We get the whole install dir
    # We do this to avoid having to copy or softlink manually the packages so that Ignition Gazebo can find them
    description_package_name = "testbed_description"
    install_dir = get_package_prefix(description_package_name)

    # Set the path to the WORLD model files - Used to find the models inside the models folder in testbed_gazebo package
    gazebo_models_path = os.path.join(pkg_testbed_gazebo, 'models')
    new_resource_paths = install_dir + '/share' + ':' + gazebo_models_path

    # Ignition Fortress uses IGN_GAZEBO_RESOURCE_PATH (GZ_SIM_RESOURCE_PATH is also set for newer versions)
    for env_var in ['IGN_GAZEBO_RESOURCE_PATH', 'GZ_SIM_RESOURCE_PATH']:
        if env_var in os.environ:
            os.environ[env_var] = os.environ[env_var] + ':' + new_resource_paths
        else:
            os.environ[env_var] = new_resource_paths

    # Ignition plugin path equivalent to GAZEBO_PLUGIN_PATH
    for plugin_var in ['IGN_GAZEBO_SYSTEM_PLUGIN_PATH', 'GZ_SIM_SYSTEM_PLUGIN_PATH']:
        if plugin_var in os.environ:
            os.environ[plugin_var] = os.environ[plugin_var] + ':' + install_dir + '/lib'
        else:
            os.environ[plugin_var] = install_dir + '/lib'

    print("IGN GAZEBO RESOURCE PATH==" + str(os.environ["IGN_GAZEBO_RESOURCE_PATH"]))
    print("IGN GAZEBO PLUGINS PATH==" + str(os.environ["IGN_GAZEBO_SYSTEM_PLUGIN_PATH"]))

    world_arg = DeclareLaunchArgument(
        'world',
        default_value=os.path.join(pkg_testbed_gazebo, 'worlds', 'testbed_playground.world'),
        description='SDF world file'
    )

    # Ignition Gazebo launch (replaces gazebo_ros/launch/gazebo.launch.py)
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py'),
        ),
        launch_arguments={
            'gz_args': ['-v 4 -r ', LaunchConfiguration('world')]
        }.items()
    )

    return LaunchDescription([
        world_arg,
        gazebo,
    ])
