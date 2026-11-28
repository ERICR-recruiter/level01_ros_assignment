from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    share = Path(get_package_share_directory('testbed_description'))
    model = xacro.process_file(str(share / 'urdf' / 'testbed.xacro')).toxml()
    return LaunchDescription([
        Node(
            package='robot_state_publisher', executable='robot_state_publisher',
            name='robot_state_publisher', output='screen',
            parameters=[{
                'robot_description': ParameterValue(model, value_type=str),
                'use_sim_time': True,
            }]),
    ])
