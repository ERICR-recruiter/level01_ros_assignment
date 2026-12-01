import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    use_sim_time = LaunchConfiguration("use_sim_time")
    map_yaml = LaunchConfiguration("map")
    use_rviz = LaunchConfiguration("use_rviz")

    use_sim_time_arg = DeclareLaunchArgument("use_sim_time", default_value="true")

    map_arg = DeclareLaunchArgument(
        "map",
        default_value=os.path.join(
            get_package_share_directory("testbed_bringup"),
            "maps", "testbed_world.yaml"),
    )

    use_rviz_arg = DeclareLaunchArgument("use_rviz", default_value="true")

    nav2_map_server = Node(
        package="nav2_map_server",
        executable="map_server",
        name="map_server",
        output="screen",
        parameters=[
            {"yaml_filename": map_yaml},
            {"use_sim_time": use_sim_time},
        ],
    )

    lifecycle_manager_map = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_map",
        output="screen",
        parameters=[
            {"node_names": ["map_server"]},
            {"use_sim_time": use_sim_time},
            {"autostart": True},
        ],
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        parameters=[{"use_sim_time": use_sim_time}],
        condition=IfCondition(use_rviz),
    )

    return LaunchDescription([
        use_sim_time_arg,
        map_arg,
        use_rviz_arg,
        nav2_map_server,
        lifecycle_manager_map,
        # rviz,
    ])