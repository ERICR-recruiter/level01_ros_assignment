# Running the demo and capturing evidence

This is the step that turns "the files are consistent" into "the robot drove".
It has to be done on a machine with ROS 2 Humble, Gazebo Classic 11 and RViz;
nothing in the development environment could run them.

Run the stages in order and take one screenshot at the end of each. The
screenshots are evidence for the three separate launch files, so keep them
separate rather than one crowded RViz window.

Throughout, `$REPO` is the checkout of this repository and `$WS` is the colcon
workspace that contains it.

```bash
export REPO=~/assignment_ws/src/<repo-name>
export WS=~/assignment_ws
export PKG="$REPO/testbed_navigation"
```

All evidence paths below are relative to the repository root; the screenshots
and logs go in `testbed_navigation/docs/evidence/`, next to this file.

---

## 0. Build once

```bash
cd "$WS"
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
mkdir -p "$PKG/docs/evidence"
```

`--symlink-install` means edits to launch files and YAML do not need a rebuild;
the map and URDF are installed from the same source tree. If you change
`CMakeLists.txt`, rebuild the affected package.

Sanity check before launching anything:

```bash
ros2 pkg list | grep testbed
# testbed_bringup, testbed_description, testbed_gazebo, testbed_navigation
python3 -m pytest "$REPO/testbed_navigation/test/static" -q
# 40 passed, 1 skipped (the skip is the launch-import test outside a ROS shell)
```

---

## 1. Start Gazebo and the robot

**Terminal A**

```bash
source "$WS/install/setup.bash"
ros2 launch testbed_bringup testbed_full_bringup.launch.py
```

Expected:

- Gazebo opens with the test world and the robot at `(0, 5)`, facing +x.
- RViz opens with the robot model and laser scan (if `rviz:=true`, the default).
- No red errors about `robot_state_publisher`, missing meshes or
  `libgazebo_ros_*`.

Verify the sensor and clock before adding navigation:

```bash
ros2 topic hz /scan          # ~10 Hz
ros2 topic hz /clock         # ~1000 Hz, or at least > 0
ros2 topic echo /scan --once --field range_max   # 12.0
```

If `/scan` is silent, the diff-drive/lidar plugin did not load; check the
Gazebo terminal for a plugin path error.

**Evidence:** `testbed_navigation/docs/evidence/00-gazebo-spawn.png` — Gazebo with the robot in the
world, and the RViz robot model. This is the "starter simulation works" shot.

---

## 2. Stage 1 — map

**Terminal B**

```bash
source "$WS/install/setup.bash"
ros2 launch testbed_navigation map_loader.launch.py
```

Expected output ends with the lifecycle manager reporting the map server
`active`. Verify:

```bash
ros2 lifecycle get /map_server
# active [3]
ros2 topic echo /map --once --field info
# resolution: 0.05, width: 405, height: 400
```

In RViz, add a **Map** display on `/map` with durability *Transient Local*.
The map should appear immediately; it is latched by the map server.

**Evidence:** `testbed_navigation/docs/evidence/01-map.png` — RViz showing the map, with the
terminal visible and `/map_server` active. This is the proof for
`map_loader.launch.py`.

If RViz shows "No map received", the PGM path resolved at runtime is wrong —
check `ros2 param get /map_server yaml_filename` and that
`$WS/install/testbed_bringup/share/testbed_bringup/maps/` contains both files.

---

## 3. Stage 2 — localization

**Terminal C**

```bash
source "$WS/install/setup.bash"
ros2 launch testbed_navigation localization.launch.py
```

AMCL starts from the known spawn pose, so do **not** click 2D Pose Estimate.
Verify:

```bash
ros2 lifecycle get /amcl
# active [3]
ros2 run tf2_ros tf2_echo map base_footprint
# translation around (0, 5), rotation near identity
ros2 topic echo /amcl_pose --once
```

In RViz add **ParticleCloud** on `/particle_cloud` and the **TF** display for
`map` and `base_footprint`. The particle cloud should be a tight cluster at
`(0, 5)`, not a cloud spread over the whole map. Drive the robot with
`ros2 topic pub` or the Gazebo teleop for a few seconds and confirm the cloud
follows it.

**Evidence:** `testbed_navigation/docs/evidence/02-localization.png` — particle cloud, laser scan
aligned with the map walls, `map → base_footprint` TF. This is the proof for
`localization.launch.py`.

If the cloud is spread out or the robot pose is offset, the usual causes are
`use_sim_time` false somewhere, or a laser range mismatch. Both are asserted by
the static tests, so the fault is probably the launch environment, not the
parameters.

---

## 4. Stage 3 — navigation

**Terminal D**

```bash
source "$WS/install/setup.bash"
ros2 launch testbed_navigation navigation.launch.py
```

Verify every server reached `active`:

```bash
for n in controller_server planner_server behavior_server bt_navigator \
         waypoint_follower velocity_smoother collision_monitor; do
  echo -n "$n: "; ros2 lifecycle get /$n
done
ros2 action list | grep navigate_to_pose
```

Send a single goal first, from RViz (**Nav2 Goal**) or:

```bash
ros2 run testbed_navigation send_goals.py --goal 0.0 -5.14 0.0 --timeout 120
```

Watch in RViz:

- global costmap showing inflation around the walls;
- local costmap around the robot;
- the global path from the planner (`/plan`);
- the robot following the path without hitting a wall.

**Evidence:** `testbed_navigation/docs/evidence/03-navigation-single-goal.png` — costmaps, global
path, robot mid-route. This is the proof for `navigation.launch.py`.

If the robot does not move, check in this order:

```bash
ros2 topic echo /cmd_vel_nav --once     # controller output
ros2 topic echo /cmd_vel_smoothed --once
ros2 topic echo /cmd_vel --once         # final command to Gazebo
ros2 topic hz /odom                     # feedback loop
```

Whichever topic is silent identifies the stage. Reproduce with
`use_collision_monitor:=false` to rule the monitor out.

---

## 5. The demo tour

```bash
ros2 run testbed_navigation send_goals.py --timeout 150 \
  | tee "$PKG/docs/evidence/tour-results.txt"
```

The script sends the six goals from the package README in order, prints one
row per goal, then a summary:

```
#  goal (x,y,yaw)     ok   time  travel  recoveries   xy_err  yaw_err
1  (0.00, -5.14, 0.00) 1   41.2   14.83           0    0.087    0.041
...
6/6 goals reached, 312.4 s total
```

The exact numbers will differ. What matters for the deliverable:

- all six goals accepted and reported `ok`;
- travel per leg is within roughly 15 % of the offline lower bound
  (13.1 / 10.5 / 19.4 / 12.7 / 22.5 / 13.0 m);
- recoveries are 0 on most legs — a recovery on every leg means the inflation
  or controller tuning is wrong, not that the map is hard;
- final XY error under ~0.10 m and yaw error under ~0.05 rad.

Paste the real table into `testbed_navigation/README.md` section 8. Do not
invent or round-trip numbers; if a leg failed, record the failure and explain
it.

**Evidence:** `testbed_navigation/docs/evidence/04-tour.png` — the final table in the terminal,
with Gazebo/RViz still visible behind it. Save the raw log as
`testbed_navigation/docs/evidence/tour-results.txt`.

---

## 6. Video

Aim for 60–90 seconds, 720p or better, no narration required. One continuous
take is more convincing than cuts.

1. **0:00–0:10** — Gazebo, robot at spawn, `/scan` visible in RViz.
2. **0:10–0:20** — start `map_loader.launch.py`; map appears.
3. **0:20–0:30** — start `localization.launch.py`; particle cloud converges at
   `(0, 5)`.
4. **0:30–1:20** — start `navigation.launch.py`; send the tour; show the robot
   leaving the room, crossing a doorway, and arriving at the far side.
5. **1:20–1:30** — the `send_goals.py` summary table.

Save as `testbed_navigation/docs/evidence/demo.mp4` (or `.webm`). Keep the terminal font large
enough that the launch file names are readable — the point of the video is that
the three stages are started separately.

Recording tools: OBS Studio, or GNOME's built-in screen recorder
(`Ctrl+Alt+Shift+R`) for a quick capture. If the video is too large for the
repository, put it on a linked drive and keep a short GIF plus the results
table in the repository.

---

## 7. Evidence checklist

```
testbed_navigation/docs/evidence/
├── 00-gazebo-spawn.png          Gazebo + robot
├── 01-map.png                   stage 1: /map loaded
├── 02-localization.png          stage 2: particle cloud + TF
├── 03-navigation-single-goal.png stage 3: costmaps + path
├── 04-tour.png                  six-goal summary
├── tour-results.txt             raw send_goals.py output
└── demo.mp4                     screen recording
```

Each screenshot should show the terminal that launched that stage, so the file
name in the command is legible. A screenshot of RViz alone does not prove which
launch file produced it.

---

## 8. Troubleshooting, in likelihood order

| Symptom | Likely cause | Check |
| --- | --- | --- |
| `package 'testbed_navigation' not found` | workspace not sourced, or build failed | `source install/setup.bash`, `colcon build --packages-select testbed_navigation` |
| map server exits asking for a YAML | `maps/` not installed, or argument path wrong | `ros2 param get /map_server yaml_filename` |
| AMCL never activates | no `/clock`, or `use_sim_time` mismatch | `ros2 topic hz /clock`; every launch argument says `use_sim_time:=true` |
| particle cloud spread across the map | wrong initial pose or laser range | `initial_pose` in `amcl_params.yaml`; `/scan` `range_max` = 12.0 |
| costmap empty | TF missing between `map`, `odom`, `base_footprint` | `ros2 run tf2_tools view_frames` |
| planner returns a path, robot does not move | controller or collision monitor gating | echo `/cmd_vel_nav`, `/cmd_vel_smoothed`, `/cmd_vel` |
| robot drives but curves on in-place turns | `wheel_separation` or `base_footprint` | run the static geometry tests |
| robot clips a doorway | inflation too small, or footprint too small | compare `footprint` with the tyre mesh bounds |
| recoveries on every leg | controller limits or inflation too aggressive | lower `inflation_radius`, raise `max_vel_theta`, check `BaseObstacle` weight |

---

## 9. What not to do

- Do not run two `map_server` nodes (stage 1 plus `localization.launch.py
  with_map:=true`) and then wonder which `/map` won.
- Do not leave `use_sim_time` false on one node; the failure is a TF timeout,
  not an obvious clock error.
- Do not paste expected numbers into the README. The value of the results table
  is that it is measured.
- Do not commit `testbed_navigation/docs/evidence/` if the video is large; link it instead and keep
  the screenshots and the text log in the repository.
