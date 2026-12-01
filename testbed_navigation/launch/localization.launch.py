import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    use_sim_time = LaunchConfiguration("use_sim_time")
    amcl_config = LaunchConfiguration("amcl_config")

    use_sim_time_arg = DeclareLaunchArgument("use_sim_time", default_value="true")

    amcl_config_arg = DeclareLaunchArgument(
        "amcl_config",
        default_value=os.path.join(
            get_package_share_directory("testbed_navigation"),
            "config", "amcl_params.yaml"),
        description="Full path to AMCL params yaml",
    )

    nav2_amcl = Node(
        package="nav2_amcl",
        executable="amcl",
        name="amcl",
        output="screen",
        emulate_tty=True,
        parameters=[
            amcl_config,
            {"use_sim_time": use_sim_time},
        ],
    )

    lifecycle_manager_localization = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_localization",
        output="screen",
        parameters=[
            {"node_names": ["amcl"]},
            {"use_sim_time": use_sim_time},
            {"autostart": True},
        ],
    )

    return LaunchDescription([
        use_sim_time_arg,
        amcl_config_arg,
        nav2_amcl,
        lifecycle_manager_localization,
    ])