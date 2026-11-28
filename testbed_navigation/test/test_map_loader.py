"""Exercise the installed launch and map assets without a simulator or /clock."""

from pathlib import Path
import time
import unittest

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
import launch_testing.actions
from nav_msgs.msg import OccupancyGrid
import pytest
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy


@pytest.mark.launch_test
def generate_test_description():
    share = Path(get_package_share_directory('testbed_navigation'))
    launch_file = share / 'launch' / 'map_loader.launch.py'
    return LaunchDescription([
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(launch_file))),
        launch_testing.actions.ReadyToTest(),
    ])


class TestMapLoader(unittest.TestCase):
    def test_installed_map(self):
        rclpy.init()
        self.addCleanup(rclpy.shutdown)
        node = rclpy.create_node('testbed_map_probe')
        self.addCleanup(node.destroy_node)
        received = []
        node.create_subscription(
            OccupancyGrid, '/map', received.append,
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                       reliability=ReliabilityPolicy.RELIABLE))
        end = time.monotonic() + 25.0
        while not received and time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.25)
        self.assertTrue(received, 'The lifecycle-managed server did not publish /map')
        grid = received[0]
        self.assertEqual(grid.header.frame_id, 'map')
        self.assertEqual((grid.info.width, grid.info.height), (405, 400))
        self.assertAlmostEqual(grid.info.resolution, 0.05)
        self.assertAlmostEqual(grid.info.origin.position.x, -10.2)
        self.assertAlmostEqual(grid.info.origin.position.y, -9.94)
        self.assertEqual(set(grid.data), {-1, 0, 100})
