"""Compare live lidar endpoints in map coordinates against occupied map cells."""
import json
import math
import statistics
import time

import rclpy
from nav_msgs.msg import OccupancyGrid
from rclpy.duration import Duration
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformException, TransformListener


def main():
    rclpy.init()
    node = rclpy.create_node('scan_alignment_probe')
    buffer = Buffer()
    listener = TransformListener(buffer, node)
    latest = {}
    node.create_subscription(
        OccupancyGrid, '/map', lambda msg: latest.update(grid=msg),
        QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(LaserScan, '/scan', lambda msg: latest.update(scan=msg),
                             qos_profile_sensor_data)
    until = time.monotonic() + 45
    while time.monotonic() < until:
        rclpy.spin_once(node, timeout_sec=0.1)
        if 'grid' not in latest or 'scan' not in latest:
            continue
        scan, grid = latest['scan'], latest['grid']
        try:
            tf = buffer.lookup_transform('map', scan.header.frame_id, Time.from_msg(scan.header.stamp))
        except TransformException:
            continue
        t, q = tf.transform.translation, tf.transform.rotation
        yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
        h, w, res = grid.info.height, grid.info.width, grid.info.resolution
        origin = grid.info.origin.position
        distances = []
        for i, r in enumerate(scan.ranges):
            if not scan.range_min < r < scan.range_max:
                continue
            angle = yaw + scan.angle_min + i*scan.angle_increment
            x = (t.x + r*math.cos(angle) - origin.x)/res
            y = (t.y + r*math.sin(angle) - origin.y)/res
            col, row = math.floor(x), math.floor(y)
            best = 1.0
            for gy in range(max(0, row-10), min(h, row+11)):
                for gx in range(max(0, col-10), min(w, col+11)):
                    if grid.data[gy*w + gx] == 100:
                        best = min(best, res*math.hypot(gx+0.5-x, gy+0.5-y))
            distances.append(best)
        if len(distances) < 20:
            continue
        print(json.dumps(dict(frame=scan.header.frame_id, hits=len(distances),
               median_wall_distance_m=statistics.median(distances),
               fraction_within_20cm=sum(d<=0.2 for d in distances)/len(distances),
               lidar_map_xy=[t.x,t.y], yaw=yaw), indent=2))
        break
    else:
        raise RuntimeError('No timestamped map/laser transform and usable scan')
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
