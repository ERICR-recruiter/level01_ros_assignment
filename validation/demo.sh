#!/usr/bin/env bash
set -eo pipefail
trap 'rc=$?; if (( rc )); then for f in gazebo map amcl navigation goal; do test ! -f "$f.log" || tail -35 "$f.log"; done; fi' EXIT
source /opt/ros/humble/setup.bash
source /tmp/assignment_ws/install/setup.bash
cd "$EVIDENCE"
Xvfb "$DISPLAY" -screen 0 1440x900x24 +extension GLX >xvfb.log 2>&1 &
for _ in {1..20}; do xdpyinfo >/dev/null 2>&1 && break; sleep 1; done
openbox >openbox.log 2>&1 &
launch() { ros2 launch "$1" "$2" >"$3.log" 2>&1 & }
active() {
  local end=$((SECONDS+100))
  while (( SECONDS < end )); do
    if timeout 8 ros2 lifecycle get "/$1" | grep -q 'active \[3\]'; then
      echo "$1 active"; return 0
    fi
    sleep 1
  done
  tail -40 ./*.log; return 1
}
capture() {
  local id
  for _ in {1..12}; do
    id=$(wmctrl -l | awk -v title="$1" 'tolower($0) ~ title {print $1; exit}')
    if [[ -n "$id" ]] && wmctrl -ia "$id"; then
      wmctrl -ir "$id" -b add,maximized_vert,maximized_horz || true
      sleep 0.5
      if import -window root "$2"; then return 0; fi
    fi
    sleep 0.5
  done
  echo "Could not capture $1" >&2
  return 0
}
mkdir -p /tmp/testbed-tools
cat > /tmp/testbed-tools/gzserver <<'DBG'
#!/bin/bash
exec gdb -q -batch -ex 'set pagination off' -ex run -ex 'thread apply all bt 6' --args /usr/bin/gzserver "$@"
DBG
chmod +x /tmp/testbed-tools/gzserver
export PATH=/tmp/testbed-tools:$PATH
# Let Gazebo finish creating the world before inserting the model.
# The normal full bringup starts the Gazebo client, state publisher and RViz.
launch testbed_bringup testbed_full_bringup.launch.py gazebo
timeout 75 ros2 topic echo /scan sensor_msgs/msg/LaserScan --qos-reliability best_effort --once --field header >scan.txt
sleep 4
capture gazebo 01-gazebo.png
launch testbed_navigation map_loader.launch.py map
active map_server
timeout 15 ros2 topic echo /map nav_msgs/msg/OccupancyGrid --qos-reliability reliable --qos-durability transient_local --qos-depth 1 --once --field info >map-info.txt || echo "Map echo timed out; inspect map_server and calibrated scan probe"
capture rviz 02-map.png
launch testbed_navigation localization.launch.py amcl
active amcl
timeout 25 ros2 topic pub --once /initialpose geometry_msgs/msg/PoseWithCovarianceStamped \
  '{header: {frame_id: map}, pose: {pose: {position: {x: 0.05, y: 4.95}, orientation: {w: 1.0}}, covariance: [0.04, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.04, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.04]}}'
timeout 25 ros2 topic echo /amcl_pose geometry_msgs/msg/PoseWithCovarianceStamped --qos-reliability reliable --qos-durability transient_local --qos-depth 1 --once >amcl-pose.txt || echo "Inspect AMCL and TF samples below"
python3 "$GITHUB_WORKSPACE/validation/scan_alignment.py" >alignment-initial.json || echo "Initial alignment sample unavailable"
capture rviz 03-localization.png
ros2 run tf2_tools view_frames >frames.log 2>&1
launch testbed_navigation navigation.launch.py navigation
for node in planner_server controller_server behavior_server bt_navigator; do active "$node"; done
ros2 node list >nodes.txt
ros2 topic list >topics.txt
ros2 action list -t >actions.txt
timeout 15 ros2 topic echo /odom nav_msgs/msg/Odometry --once --field pose.pose.position >odom-before.txt
timeout 10 gz model -m testbed -p >gazebo-before.txt || true
timeout 120 ros2 topic echo /cmd_vel geometry_msgs/msg/Twist --once --filter 'abs(m.linear.x) + abs(m.angular.z) > 0.001' >velocity.txt &
vel_probe=$!
timeout 150 ros2 topic echo /plan nav_msgs/msg/Path --once --field header >plan-header.txt &
plan_probe=$!
timeout 180 ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  '{pose: {header: {frame_id: map}, pose: {position: {x: 1.0, y: 5.0}, orientation: {w: 1.0}}}}' --feedback >goal.log 2>&1 &
goal_pid=$!
wait "$plan_probe"
capture rviz 04-goal.png
wait "$vel_probe"
capture gazebo 05-motion.png
wait "$goal_pid"
cat goal.log | tail -15
grep -iq 'status: SUCCEEDED' goal.log
timeout 15 ros2 topic echo /odom nav_msgs/msg/Odometry --once --field pose.pose.position >odom-after.txt
timeout 10 gz model -m testbed -p >gazebo-after.txt || true
python3 "$GITHUB_WORKSPACE/validation/scan_alignment.py" >alignment-final.json || echo "Final alignment sample unavailable"
timeout 15 ros2 topic echo /amcl_pose geometry_msgs/msg/PoseWithCovarianceStamped --qos-reliability reliable --qos-durability transient_local --qos-depth 1 --once >amcl-final.txt || echo "Final pose topic sample missing"
capture rviz 06-result.png
python3 - <<'PY'
import math, yaml
def xy(name):
    with open(name) as f:
        m=next(yaml.safe_load_all(f))
    return (m["x"], m["y"])
a,b=xy("odom-before.txt"),xy("odom-after.txt")
d=math.dist(a,b)
print("Gazebo drive odometry displacement (m):",d)
assert d>0.35
PY
