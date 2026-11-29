from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    bringup = Path(get_package_share_directory('testbed_bringup'))
    share = Path(get_package_share_directory('testbed_navigation'))
    return LaunchDescription([
        DeclareLaunchArgument(
            'map', default_value=str(bringup / 'maps' / 'testbed_world.yaml'),
            description='Full path to an occupancy map YAML file'),
        Node(
            package='nav2_map_server', executable='map_server', name='map_server',
            output='screen', parameters=[
                str(share / 'config' / 'map_server_params.yaml'),
                {'yaml_filename': ParameterValue(LaunchConfiguration('map'), value_type=str)}]),
        Node(
            package='nav2_lifecycle_manager', executable='lifecycle_manager',
            name='map_lifecycle_manager', output='screen',
            parameters=[{'use_sim_time': True, 'autostart': True, 'node_names': ['map_server']}]),
    ])
