#!/usr/bin/env python3
"""Send NavigateToPose goals one after another and print a result table.

Produces the numbers for the results table in the package README. It talks to
/navigate_to_pose directly (no nav2_simple_commander dependency) and measures
what actually happened:

  * wall time and the navigation_time reported by the action feedback
  * path length integrated from /odom
  * recoveries triggered, from the feedback field number_of_recoveries
  * final XY and yaw error, comparing the goal with the last feedback pose

Examples:
    ros2 run testbed_navigation send_goals.py
    ros2 run testbed_navigation send_goals.py --goal 3.0 3.0 0.0 --goal -3.0 6.0 1.57
    ros2 run testbed_navigation send_goals.py --timeout 180
"""
import argparse
import math
import sys
import time

import rclpy
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.node import Node

# Reached from the spawn point (0.0, 5.0). Every point was checked against the
# occupancy grid beforehand: the widest route to each needs at least 0.45 m of
# clearance, and the robot's half-width is 0.215 m.
DEFAULT_TOUR = [
    (0.0, -5.14, 0.0),     # straight through the middle doorway
    (9.0, -8.64, 1.57),    # far south-east corner
    (-9.0, -8.64, -1.57),  # far south-west corner
    (-9.0, 1.36, 0.0),     # west room
    (9.0, 8.86, 0.0),      # north-east corner
    (0.0, 5.0, 3.14),      # back to the start, facing the other way
]


def yaw_of(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                      1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


class GoalRunner(Node):
    def __init__(self):
        super().__init__('send_goals')
        self.client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.odom_xy = None
        self.travel = 0.0
        self.amcl_pose = None
        self.create_subscription(Odometry, 'odom', self.on_odom, 20)
        self.create_subscription(
            PoseWithCovarianceStamped, 'amcl_pose', self.on_amcl, 10)

    def on_odom(self, msg):
        xy = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        if self.odom_xy is not None:
            self.travel += math.hypot(xy[0] - self.odom_xy[0], xy[1] - self.odom_xy[1])
        self.odom_xy = xy

    def on_amcl(self, msg):
        self.amcl_pose = msg.pose.pose

    def run_goal(self, x, y, yaw, timeout):
        goal = NavigateToPose.Goal()
        goal.pose = PoseStamped()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x = float(x)
        goal.pose.pose.position.y = float(y)
        goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal.pose.pose.orientation.w = math.cos(yaw / 2.0)

        record = {'goal': (x, y, yaw), 'ok': False, 'recoveries': 0,
                  'nav_time': 0.0, 'error_xy': float('nan'),
                  'error_yaw': float('nan'), 'note': '',
                  'wall_time': 0.0, 'travel': 0.0, 'last_pose': None}

        if not self.client.wait_for_server(timeout_sec=20.0):
            record['note'] = 'action server unavailable'
            return record

        self.travel = 0.0
        self.odom_xy = None
        started = time.monotonic()
        try:
            handle = None
            timed_out_send = False
            # DDS discovery on /navigate_to_pose can lag the first send, so
            # retry the goal a few times before treating a timeout as fatal.
            for attempt in range(3):
                started = time.monotonic()
                send = self.client.send_goal_async(
                    goal, feedback_callback=partial_feedback(record))
                rclpy.spin_until_future_complete(self, send, timeout_sec=15.0)
                if send.done():
                    handle = send.result()
                    timed_out_send = False
                    break
                timed_out_send = True
                if attempt < 2:
                    self.get_logger().warn('goal send response timed out; retrying')
                    time.sleep(2.0)
            if timed_out_send:
                record['note'] = 'goal send timed out'
                return record
            if handle is None or not handle.accepted:
                record['note'] = 'goal rejected'
                return record

            result = handle.get_result_async()
            while not result.done() and (time.monotonic() - started) < timeout:
                rclpy.spin_once(self, timeout_sec=0.1)
            if not result.done():
                handle.cancel_goal_async()
                record['note'] = f'timed out after {timeout:.0f} s'
                return record

            outcome = result.result()
            record['ok'] = (outcome.status == 4)  # GoalStatus.STATUS_SUCCEEDED
            if not record['ok']:
                record['note'] = f'action status {outcome.status}'
            # Humble's NavigateToPose result is std_msgs/Empty, so the pose
            # comes from the last feedback; fall back to AMCL if none arrived.
            final = record['last_pose']
            if final is None:
                final = self.amcl_pose
            if final is None:
                record['note'] = 'no pose feedback or /amcl_pose'
            else:
                record['error_xy'] = math.hypot(
                    final.position.x - x, final.position.y - y)
                record['error_yaw'] = abs(wrap(yaw_of(final.orientation) - yaw))
            return record
        finally:
            record['wall_time'] = time.monotonic() - started
            record['travel'] = self.travel


def partial_feedback(record):
    def cb(msg):
        record['recoveries'] = max(record['recoveries'], msg.feedback.number_of_recoveries)
        record['nav_time'] = msg.feedback.navigation_time.sec + \
            msg.feedback.navigation_time.nanosec * 1e-9
        record['last_pose'] = msg.feedback.current_pose.pose
    return cb


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--goal', nargs=3, type=float, action='append',
                        metavar=('X', 'Y', 'YAW'),
                        help='goal in the map frame; repeat for several goals')
    parser.add_argument('--timeout', type=float, default=120.0,
                        help='seconds allowed per goal (default 120)')
    args = parser.parse_args(argv)

    goals = [tuple(g) for g in args.goal] if args.goal else DEFAULT_TOUR
    rclpy.init()
    node = GoalRunner()
    results = []
    try:
        for index, (x, y, yaw) in enumerate(goals, start=1):
            node.get_logger().info(f'goal {index}/{len(goals)}: ({x:.2f}, {y:.2f}, {yaw:.2f})')
            results.append(node.run_goal(x, y, yaw, args.timeout))
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

    print('\n{:<3} {:>16} {:>6} {:>8} {:>8} {:>9} {:>8} {:>7}'.format(
        '#', 'goal (x, y, yaw)', 'ok', 'time s', 'travel m', 'recoveries',
        'err xy m', 'err yaw'))
    total = 0.0
    for index, rec in enumerate(results, start=1):
        x, y, yaw = rec['goal']
        total += rec['wall_time'] if rec['ok'] else 0.0
        print('{:<3} {:>16} {:>6} {:>8.1f} {:>8.2f} {:>9d} {:>8.3f} {:>7.3f} {}'.format(
            index, f'({x:.2f},{y:.2f},{yaw:.2f})', 'yes' if rec['ok'] else 'NO',
            rec['wall_time'], rec['travel'], rec['recoveries'], rec['error_xy'],
            rec['error_yaw'], rec['note']))
    successes = sum(1 for rec in results if rec['ok'])
    print(f'\n{successes}/{len(results)} goals reached, {total:.1f} s total')
    return 0 if successes == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
