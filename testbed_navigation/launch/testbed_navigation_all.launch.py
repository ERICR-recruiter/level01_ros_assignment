"""Convenience: map_loader + localization + navigation + RViz in one command."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    pkg = get_package_share_directory('testbed_navigation')

    def include(name):
        return IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(pkg, 'launch', name)))

    return LaunchDescription([
        include('map_loader.launch.py'),
        include('localization.launch.py'),
        include('navigation.launch.py'),
        Node(package='rviz2', executable='rviz2', name='rviz_nav', output='screen',
             arguments=['-d', os.path.join(pkg, 'rviz', 'navigation.rviz')],
             parameters=[{'use_sim_time': True}]),
    ])
