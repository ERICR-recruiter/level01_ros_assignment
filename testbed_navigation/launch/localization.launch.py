import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    nav_pkg = get_package_share_directory('testbed_navigation')
    bringup_pkg = get_package_share_directory('testbed_bringup')

    default_map = os.path.join(bringup_pkg, 'maps', 'testbed_world.yaml')
    default_params = os.path.join(nav_pkg, 'config', 'amcl_params.yaml')

    map_arg = DeclareLaunchArgument(
        'map', default_value=default_map,
        description='Full path to the map yaml file')
    params_arg = DeclareLaunchArgument(
        'params_file', default_value=default_params,
        description='Full path to the AMCL params file')
    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        description='Use simulation clock')

    map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[{
            'yaml_filename': LaunchConfiguration('map'),
            'use_sim_time': LaunchConfiguration('use_sim_time'),
        }])

    amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[LaunchConfiguration('params_file')])

    lifecycle_manager = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
            'autostart': True,
            'node_names': ['map_server', 'amcl'],
        }])

    return LaunchDescription([
        map_arg,
        params_arg,
        use_sim_time_arg,
        map_server,
        amcl,
        lifecycle_manager,
    ])