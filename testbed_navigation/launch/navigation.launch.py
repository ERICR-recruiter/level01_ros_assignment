"""Step 3 - navigation servers, each loading its nav2 plugins from nav2_params.yaml.

planner_server    -> global path      (plugin: NavfnPlanner)        action: /compute_path_to_pose
controller_server -> path following   (plugin: RegulatedPurePursuit) action: /follow_path
behavior_server   -> recoveries       (plugins: Spin, BackUp, Wait)  actions: /spin /backup /wait
bt_navigator      -> behaviour tree that calls the actions above     action: /navigate_to_pose
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg = get_package_share_directory('testbed_navigation')
    params_file = LaunchConfiguration('params_file')
    bt_xml = LaunchConfiguration('bt_xml')
    use_sim_time = LaunchConfiguration('use_sim_time')

    # Order matters: bt_navigator must come last so the action servers it calls already exist.
    lifecycle_nodes = ['controller_server', 'planner_server', 'behavior_server', 'bt_navigator']

    common = [params_file, {'use_sim_time': use_sim_time}]

    return LaunchDescription([
        DeclareLaunchArgument(
            'params_file',
            default_value=os.path.join(pkg, 'config', 'nav2_params.yaml'),
            description='Nav2 parameter file'),
        DeclareLaunchArgument(
            'bt_xml',
            default_value=os.path.join(pkg, 'behavior_trees', 'navigate_to_pose.xml'),
            description='Behaviour tree used for NavigateToPose'),
        DeclareLaunchArgument('use_sim_time', default_value='true'),

        Node(package='nav2_controller', executable='controller_server',
             name='controller_server', output='screen', parameters=common),

        Node(package='nav2_planner', executable='planner_server',
             name='planner_server', output='screen', parameters=common),

        Node(package='nav2_behaviors', executable='behavior_server',
             name='behavior_server', output='screen', parameters=common),

        Node(package='nav2_bt_navigator', executable='bt_navigator',
             name='bt_navigator', output='screen',
             parameters=[params_file, {'use_sim_time': use_sim_time,
                                       'default_nav_to_pose_bt_xml': bt_xml}]),

        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='lifecycle_manager_navigation', output='screen',
             parameters=[{'use_sim_time': use_sim_time,
                          'autostart': True,
                          'node_names': lifecycle_nodes}]),
    ])
