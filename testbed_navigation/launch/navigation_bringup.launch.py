from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():

    bringup_dir = get_package_share_directory('testbed_bringup')
    nav_dir = get_package_share_directory('testbed_navigation')

    # Robot simulation bringup
    robot_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                bringup_dir,
                'launch',
                'testbed_full_bringup.launch.py'
            )
        )
    )

    # Map server
    map_loader = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav_dir, 'launch', 'map_loader.launch.py')
        )
    )

    # AMCL localization
    localization = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav_dir, 'launch', 'localisation.launch.py')
        )
    )

    # Nav2 navigation
    navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav_dir, 'launch', 'navigation.launch.py')
        )
    )

    return LaunchDescription([

        robot_bringup,

        # 2. Allow robot and sensors to initialise
        TimerAction(
            period=15.0,
            actions=[map_loader]
        ),

        # 3. Start localization
        TimerAction(
            period=22.0,
            actions=[localization]
        ),

        # 4. Start navigation
        TimerAction(
            period=30.0,
            actions=[navigation]
        )
    ])