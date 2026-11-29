from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('testbed_navigation'))
    params = str(share / 'config' / 'nav2_params.yaml')
    trees = Path(get_package_share_directory('nav2_bt_navigator')) / 'behavior_trees'
    servers = [
        ('nav2_planner', 'planner_server'),
        ('nav2_controller', 'controller_server'),
        ('nav2_behaviors', 'behavior_server'),
    ]
    nodes = [
        Node(package=pkg, executable=name, name=name, output='screen', parameters=[params])
        for pkg, name in servers
    ]
    nodes.append(Node(
        package='nav2_bt_navigator', executable='bt_navigator', name='bt_navigator',
        output='screen', parameters=[params, {
            'default_nav_to_pose_bt_xml': str(trees / 'navigate_to_pose_w_replanning_and_recovery.xml'),
        }]))
    nodes.append(Node(
        package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='navigation_lifecycle_manager', output='screen', parameters=[{
            'use_sim_time': True, 'autostart': True,
            'node_names': [name for _, name in servers] + ['bt_navigator'],
        }]))
    return LaunchDescription(nodes)
