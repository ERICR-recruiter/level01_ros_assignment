import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Paths to your package and the package holding the map which was bringup earlier
    testbed_navigation_dir = get_package_share_directory('testbed_navigation')
    map_pkg_dir = get_package_share_directory('testbed_navigation')

    default_params_file = os.path.join(testbed_navigation_dir, 'config', 'map_server_params.yaml')
    default_map_file = os.path.join(map_pkg_dir, 'maps', 'testbed_map.yaml')

    use_sim_time = LaunchConfiguration('use_sim_time')
    params_file = LaunchConfiguration('params_file')
    map_yaml_file = LaunchConfiguration('map')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock if true',
    )

    declare_params_file = DeclareLaunchArgument(
        'params_file',
        default_value=default_params_file,
        description='Full path to the map_server parameters file',
    )

    declare_map_file = DeclareLaunchArgument(
        'map',
        default_value=default_map_file,
        description='Full path to the map YAML file to load',
    )

    # 1. Start the map_server lifecycle node
    map_server_node = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            params_file,
            {'use_sim_time': use_sim_time, 'yaml_filename': map_yaml_file},
        ],
    )

    # 2. Start the lifecycle manager to configure and activate map_server
    lifecycle_manager_node = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_map',
        output='screen',
        parameters=[
            {
                'use_sim_time': use_sim_time,
                'autostart': True,
                'node_names': ['map_server'],
            }
        ],
    )

    return LaunchDescription([
        declare_use_sim_time,
        declare_params_file,
        declare_map_file,
        map_server_node,
        lifecycle_manager_node,
    ])
