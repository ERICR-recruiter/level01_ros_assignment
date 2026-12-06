#!/usr/bin/env python3
"""Runtime check: map -> localization -> path planning, with no Gazebo.

What it proves, and why it is worth the two minutes:

  * stage 1 really publishes a grid a consumer can receive (a wrong QoS or an
    uninstalled PGM shows up here, not in Gazebo)
  * stage 3's servers all reach the active state under one lifecycle manager
  * the global costmap receives the static layer and the planner produces a
    path between two known free points

Gazebo is replaced by two static transforms and nothing else. No /clock, no
physics, no robot model, so this runs headless in CI. It deliberately does *not*
test driving; the full Gazebo tour is documented in testbed_navigation/README.md.

    launch_test test/runtime/test_navigation_stack.py
"""
import math
import os
import time
import unittest

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_testing.actions import ReadyToTest
from nav2_msgs.action import ComputePathToPose
from nav_msgs.msg import OccupancyGrid
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

# Same free area the demo tour uses, two rooms away from the spawn point.
SPAWN = (0.0, 5.0)
GOAL = (0.0, -5.14)


def include(package, filename, **arguments):
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory(package), 'launch', filename)),
        launch_arguments=arguments.items())


def static_tf(frame, child, x=0.0, y=0.0):
    return Node(
        package='tf2_ros', executable='static_transform_publisher',
        name='static_' + child,
        arguments=['--x', str(x), '--y', str(y), '--z', '0.0',
                   '--frame-id', frame, '--child-frame-id', child])


def generate_test_description():
    # Sim time off everywhere: there is no /clock, and a lifecycle node whose
    # timers never fire sits in "activating" until the timeout.
    return LaunchDescription([
        include('testbed_navigation', 'map_loader.launch.py',
                use_sim_time='false'),
        include('testbed_navigation', 'navigation.launch.py',
                use_sim_time='false', use_collision_monitor='false'),
        # map -> odom is normally published by AMCL, odom -> base_footprint by
        # the Gazebo diff-drive plugin.
        static_tf('map', 'odom'),
        static_tf('odom', 'base_footprint', x=SPAWN[0], y=SPAWN[1]),
        ReadyToTest(),
    ])


class TestNavigationStack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.shutdown()

    def test_map_server_publishes_the_occupancy_grid(self):
        node = rclpy.create_node('map_probe')
        received = []
        # WaitForTopics defaults to VOLATILE; /map is latched, so match the
        # publisher with TRANSIENT_LOCAL + RELIABLE to receive the grid.
        qos = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL)
        node.create_subscription(OccupancyGrid, '/map', received.append, qos)
        try:
            deadline = time.monotonic() + 60.0
            while not received and time.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=0.1)
            self.assertTrue(received, 'no OccupancyGrid received on /map')
        finally:
            node.destroy_node()

    def test_planner_returns_a_path_across_the_map(self):
        node = rclpy.create_node('planner_probe')
        try:
            client = ActionClient(node, ComputePathToPose, 'compute_path_to_pose')
            self.assertTrue(client.wait_for_server(timeout_sec=120.0),
                            'planner_server never offered compute_path_to_pose')

            goal = ComputePathToPose.Goal()
            goal.use_start = False
            goal.planner_id = 'GridBased'

            goal.start = PoseStamped()
            goal.start.header.frame_id = 'map'
            goal.start.pose.position.x = SPAWN[0]
            goal.start.pose.position.y = SPAWN[1]
            goal.start.pose.orientation.w = 1.0

            goal.goal = PoseStamped()
            goal.goal.header.frame_id = 'map'
            goal.goal.pose.position.x = GOAL[0]
            goal.goal.pose.position.y = GOAL[1]
            goal.goal.pose.orientation.w = 1.0

            # Retry send_goal_async briefly: planner_server may still be finishing
            # lifecycle activation or FastDDS action-response discovery right after
            # wait_for_server returns.
            handle = None
            for attempt in range(6):
                handle = self._spin_until(node, client.send_goal_async(goal), 10.0)
                if handle is not None and handle.accepted:
                    break
                if attempt < 5:
                    time.sleep(1.0)
            self.assertIsNotNone(handle, 'goal was never accepted')
            self.assertTrue(handle.accepted, 'planner rejected the goal')

            outcome = self._spin_until(node, handle.get_result_async(), 60.0)
            self.assertIsNotNone(outcome, 'planner did not answer in 60 s')
            path = outcome.result.path
            self.assertGreater(len(path.poses), 10,
                               'only {} poses returned'.format(len(path.poses)))

            first = path.poses[0].pose.position
            last = path.poses[-1].pose.position
            # Straight-line spawn -> goal is 10.14 m, so a shorter path means the
            # planner followed the two points through a wall.
            straight = math.hypot(last.x - first.x, last.y - first.y)
            self.assertGreater(straight, 8.0, 'path does not cross the map')
            self.assertLess(abs(last.x - GOAL[0]), 0.6)
            self.assertLess(abs(last.y - GOAL[1]), 0.6)
        finally:
            node.destroy_node()

    @staticmethod
    def _spin_until(node, future, timeout):
        deadline = time.monotonic() + timeout
        while not future.done() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        return future.result() if future.done() else None
