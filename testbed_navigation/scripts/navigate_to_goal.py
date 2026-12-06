#!/usr/bin/env python3
"""Simple ROS 2 action client to send a NavigateToPose goal to Nav2."""

import math
import sys

from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
import rclpy
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter


class GoalSender(Node):
    """Sends a single NavigateToPose goal and logs progress."""

    def __init__(self) -> None:
        super().__init__(
            'testbed_goal_sender',
            parameter_overrides=[
                Parameter('use_sim_time', Parameter.Type.BOOL, True)
            ],
        )
        self._client = ActionClient(self, NavigateToPose, 'navigate_to_pose')

    def send_goal(self, x: float, y: float, yaw_rad: float = 0.0) -> int:
        self.get_logger().info('Waiting for navigate_to_pose action server...')
        if not self._client.wait_for_server(timeout_sec=30.0):
            self.get_logger().error('navigate_to_pose action server not available')
            return 1

        goal_msg = NavigateToPose.Goal()
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = x
        pose.pose.position.y = y
        pose.pose.position.z = 0.0
        pose.pose.orientation.z = math.sin(yaw_rad / 2.0)
        pose.pose.orientation.w = math.cos(yaw_rad / 2.0)
        goal_msg.pose = pose

        self.get_logger().info(f'Sending goal: x={x:.2f}, y={y:.2f}, yaw={yaw_rad:.2f}')
        send_future = self._client.send_goal_async(
            goal_msg, feedback_callback=self._feedback_cb
        )
        rclpy.spin_until_future_complete(self, send_future)
        goal_handle = send_future.result()

        if not goal_handle or not goal_handle.accepted:
            self.get_logger().error('Goal rejected by navigate_to_pose server')
            return 2

        self.get_logger().info('Goal accepted; waiting for result...')
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        result = result_future.result()

        if result.status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info('Navigation succeeded!')
            return 0

        self.get_logger().error(f'Navigation failed with status: {result.status}')
        return 3

    def _feedback_cb(self, feedback_msg) -> None:
        dist = feedback_msg.feedback.distance_remaining
        self.get_logger().info(
            f'Distance remaining: {dist:.2f} m', throttle_duration_sec=2.0
        )


def main() -> int:
    rclpy.init()
    x = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5
    y = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0

    node = GoalSender()
    try:
        return node.send_goal(x, y, yaw)
    except (KeyboardInterrupt, ExternalShutdownException):
        return 130
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
