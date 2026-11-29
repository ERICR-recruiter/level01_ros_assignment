from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('testbed_navigation'))
    return LaunchDescription([
        Node(
            package='nav2_amcl', executable='amcl', name='amcl', output='screen',
            parameters=[str(share / 'config' / 'amcl_params.yaml')]),
        Node(
            package='nav2_lifecycle_manager', executable='lifecycle_manager',
            name='localization_lifecycle_manager', output='screen',
            parameters=[{'use_sim_time': True, 'autostart': True, 'node_names': ['amcl']}]),
    ])
