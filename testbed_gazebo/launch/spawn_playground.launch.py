#!/usr/bin/env python3
"""Start Gazebo Classic with the testbed playground world."""

import os

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    pkg_gazebo_ros = get_package_share_directory("gazebo_ros")
    pkg_testbed_gazebo = get_package_share_directory("testbed_gazebo")

    # The world files reference models by name (Fence1, box_room, ...), so the
    # models directory has to be on GAZEBO_MODEL_PATH whether it is found in the
    # source tree or in the install tree.
    gazebo_models_path = os.path.join(pkg_testbed_gazebo, "models")
    install_share = os.path.join(get_package_prefix("testbed_description"), "share")

    if "GAZEBO_MODEL_PATH" in os.environ:
        os.environ["GAZEBO_MODEL_PATH"] += ":" + install_share + ":" + gazebo_models_path
    else:
        os.environ["GAZEBO_MODEL_PATH"] = install_share + ":" + gazebo_models_path

    if "GAZEBO_PLUGIN_PATH" in os.environ:
        os.environ["GAZEBO_PLUGIN_PATH"] += ":" + install_share + "/../lib"
    else:
        os.environ["GAZEBO_PLUGIN_PATH"] = install_share + "/../lib"

    world = LaunchConfiguration("world")

    # The world argument used to be declared and then dropped, so gazebo.launch.py
    # always started its own empty world and every model failed to resolve.
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, "launch", "gazebo.launch.py"),
        ),
        launch_arguments={"world": world}.items(),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            "world",
            default_value=os.path.join(
                pkg_testbed_gazebo, "worlds", "testbed_playground.world"),
            description="Absolute path to the SDF world file"),
        gazebo,
    ])
