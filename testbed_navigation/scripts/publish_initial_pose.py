#!/usr/bin/python3

import math

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.node import Node


class InitialPosePublisher(Node):
    def __init__(self):
        super().__init__("initial_pose_publisher")
        self.declare_parameter("publish_initial_pose", True)
        self.declare_parameter("x", 0.0)
        self.declare_parameter("y", 5.0)
        self.declare_parameter("yaw", 0.0)

        self.publisher = self.create_publisher(
            PoseWithCovarianceStamped,
            "/initialpose",
            10,
        )
        self.published = 0
        self.timer = self.create_timer(1.0, self.publish_initial_pose)

    def publish_initial_pose(self):
        if not self.get_parameter("publish_initial_pose").value:
            self.get_logger().info("Initial pose publication disabled")
            self.timer.cancel()
            return
        if self.published >= 5:
            self.timer.cancel()
            return

        x = float(self.get_parameter("x").value)
        y = float(self.get_parameter("y").value)
        yaw = float(self.get_parameter("yaw").value)

        message = PoseWithCovarianceStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = "map"
        message.pose.pose.position.x = x
        message.pose.pose.position.y = y
        message.pose.pose.position.z = 0.0
        message.pose.pose.orientation.z = math.sin(yaw / 2.0)
        message.pose.pose.orientation.w = math.cos(yaw / 2.0)
        message.pose.covariance[0] = 0.25
        message.pose.covariance[7] = 0.25
        message.pose.covariance[35] = 0.0685

        self.publisher.publish(message)
        self.published += 1
        if self.published == 1:
            self.get_logger().info(
                f"Published initial pose x={x:.2f}, y={y:.2f}, yaw={yaw:.2f}"
            )


def main(args=None):
    rclpy.init(args=args)
    node = InitialPosePublisher()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
