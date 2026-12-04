# testbed_navigation

Manual Nav2 bring-up for the **Testbed-T1.0.0** differential-drive robot on
ROS 2 Humble. Nothing here calls `nav2_bringup`: the map server, AMCL and every
navigation server are started as individual nodes, in three separate stages, so
each stage can be inspected before the next one is added.

```
stage 1  map_loader.launch.py    map_server + its lifecycle manager
stage 2  localization.launch.py  amcl + its lifecycle manager
stage 3  navigation.launch.py    planner, controller, behaviors, BT, waypoints,
                                 smoother, collision monitor + one lifecycle manager
```

`testbed_navigation.launch.py` includes all three in order for convenience; the
three separate files are the actual deliverable and are what the assignment
asks for.

---

## 1. Package layout

| Path | Purpose |
| --- | --- |
| `launch/map_loader.launch.py` | Stage 1. `nav2_map_server/map_server` + `nav2_lifecycle_manager`. Publishes `/map`. |
| `launch/localization.launch.py` | Stage 2. `nav2_amcl/amcl` + lifecycle manager. Publishes `map->odom`, `/amcl_pose`, `/particle_cloud`. |
| `launch/navigation.launch.py` | Stage 3. Controller, planner, behavior server, BT navigator, waypoint follower, velocity smoother, optional collision monitor, one lifecycle manager. |
| `launch/testbed_navigation.launch.py` | Convenience wrapper: stages 1+2+3, plus RViz. |
| `config/map_server_params.yaml` | map_server parameters (map topic/frame; path injected by launch). |
| `config/amcl_params.yaml` | AMCL frames, initial pose, motion model, particle filter, laser model. |
| `config/nav2_params.yaml` | Costmaps, NavFn, DWB, recoveries, BT plugin list, smoother, collision monitor. |
| `behavior_trees/navigate_to_pose_testbed.xml` | Replanning + round-robin recovery tree for `NavigateToPose`. |
| `rviz/navigation.rviz` | Map, costmaps, path, laser, particle cloud, robot footprint. |
| `scripts/send_goals.py` | Sends `NavigateToPose` goals and prints a result table (time, path length, recoveries, final error). |
| `test/static/` | ROS-free tests: install rules, manifests, params, URDF/map geometry. |
| `test/runtime/` | `launch_testing` check: map -> costmap -> planned path, no Gazebo. |
| `docs/ENGINEERING_NOTES.md` | Derivations, deliberate non-changes, known limitations. |
| `docs/RUN_AND_CAPTURE.md` | Exact demo commands and screenshot/video checklist. |
| `docs/evidence/` | Stage PNGs (`00`–`04`), `demo.mp4` (`720p`, `78.0 s`), `demo.gif`, and `tour-results.txt`. |

The code is split this way on purpose: launch files only wire nodes together,
YAML only holds numbers, and the behaviour tree only holds control flow. There
is no Python logic in the launch files beyond argument plumbing.

---

## 2. Build

```bash
mkdir -p ~/assignment_ws/src
cd ~/assignment_ws/src
# clone the repository here, then:
cd ~/assignment_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

The package is `ament_cmake` but installs only data and one Python script, so
the build is instant. `testbed_description`, `testbed_gazebo` and
`testbed_bringup` must be in the same workspace: the map is read from
`testbed_bringup/maps` and the robot model from `testbed_description`.

---

## 3. Running the simulation

Terminal 1 — simulator and robot (no navigation):

```bash
ros2 launch testbed_bringup testbed_full_bringup.launch.py
```

Useful arguments: `world:=/abs/path.world`, `rviz:=false`, `spawn_y:=5.0`
(the last one moves the robot and must match `amcl_params.yaml` if changed).

Wait until Gazebo shows the robot and `ros2 topic hz /scan` reports ~10 Hz.

---

## 4. Running the navigation stack, stage by stage

### Stage 1 — map

```bash
ros2 launch testbed_navigation map_loader.launch.py
```

Expected: `[map_server]: Creating` then `Activating`, and:

```bash
ros2 topic echo /map --once --field info
# resolution: 0.05, width: 405, height: 400
ros2 lifecycle get /map_server      # active
```

In RViz add a Map display on `/map` (transient-local). If the map is missing,
the image path in `testbed_bringup/maps/testbed_world.yaml` is wrong or the
`maps` directory was not installed.

### Stage 2 — localization

```bash
ros2 launch testbed_navigation localization.launch.py
```

Expected: `amcl` activates, `map->odom` appears, and the particle cloud
collapses around (0, 5):

```bash
ros2 run tf2_ros tf2_echo map base_footprint
ros2 topic echo /amcl_pose --once
```

AMCL starts from the known spawn pose (`set_initial_pose: true`), so no
2D Pose Estimate click is needed. If you moved the robot with `spawn_y`, set
`initial_pose.y` in `config/amcl_params.yaml` to match.

`with_map:=true` starts stage 1 too, for a two-terminal demo. Keep it `false`
when stage 1 already runs, otherwise two `map_server` nodes compete for the
same name.

### Stage 3 — navigation

```bash
ros2 launch testbed_navigation navigation.launch.py
```

Expected servers, all `active`:

```bash
ros2 lifecycle get /planner_server
ros2 lifecycle get /controller_server
ros2 lifecycle get /bt_navigator
ros2 action list | grep navigate_to_pose
```

Send a goal from RViz (**Nav2 Goal**) or from the helper script:

```bash
ros2 run testbed_navigation send_goals.py
ros2 run testbed_navigation send_goals.py --goal 3.0 3.0 0.0 --timeout 90
```

`use_collision_monitor:=false` removes the final safety gate when debugging a
"robot does not move" problem; the smoother then publishes `/cmd_vel` directly.

### All three at once

```bash
ros2 launch testbed_navigation testbed_navigation.launch.py
ros2 launch testbed_navigation testbed_navigation.launch.py rviz:=false
```

---

## 5. Why these parameters

**Footprint.** `[[0.185, 0.215], [0.185, -0.215], [-0.185, -0.215],
[-0.185, 0.215]]` in `base_footprint`. The body is 0.35 x 0.35 m and the tyres
span 0.406 m (0.35 m body + 2 x 0.028 m of wheel and hub). Half-extents 0.185 x
0.215 cover the body plus the tyre edges with a small margin. Inscribed radius
0.185 m, circumscribed 0.284 m.

**`base_footprint` at the axle midpoint.** Nav2 rotates the footprint about
`base_footprint`; if that frame is not on the drive axle, in-place turns
translate the robot. The joint origin is derived from the wheel hubs in the CAD
frame, not guessed — see `docs/ENGINEERING_NOTES.md`.

**Inflation 0.55 m, cost scaling 4.0.** 0.55 m is ~3x the inscribed radius.
The map's narrowest doorway is 0.85 m, leaving 0.45 m of clearance at the
tightest point of any route used by the demo tour, so the inflation never seals
a doorway a 0.43 m-wide robot can pass. High inflation biases NavFn toward room
centres, away from wall-hugging paths that DWB then has to correct. The
`BaseObstacle` critic is weighted down to 0.02 because the costmap is already
inflated; leaving it at the default makes the robot refuse doorways whose
centre is still free.

**0.30 m/s, 1.0 rad/s.** Comfortable for a 0.05 m wheel radius in Gazebo
Classic (~1.5 wheel revolutions per second) and slow enough that the 20 Hz
controller and 0.05 m costmap resolution do not alias. The velocity smoother
repeats the same acceleration limits so DWB only proposes trajectories that
survive smoothing.

**AMCL initial pose (0, 5, 0).** The map origin `[-10.2, -9.94]` was chosen so
the map frame coincides with the Gazebo world frame. The spawn pose is
therefore known in map coordinates, and the filter starts converged instead of
spreading particles over the whole map. `first_map_only: false` keeps the
estimate if map_server is restarted; `recovery_alpha_*` is zero because nothing
in simulation teleports the robot.

**Laser 0.10–12.0 m in both places.** `testbed.gazebo` caps the simulated ray at
12 m and `amcl_params.yaml` uses the same limits. If they disagree, AMCL either
discards valid beams or models beams that cannot exist. `max_beams: 60` of 300
is plenty at 0.05 m map resolution.

**Behavior tree.** `RateController(1 Hz)` replans while driving;
`PipelineSequence` keeps the last path if a replan fails; each
`ComputePathToPose`/`FollowPath` is wrapped in a one-retry costmap clear; the
outer `RecoveryNode` has six retries feeding a `RoundRobin` of clear-costmaps,
spin 90 deg, wait 3 s, back up 0.25 m. `GoalUpdated` aborts recoveries the
moment a new goal arrives. `planner_id="GridBased"` and
`controller_id="FollowPath"` match the plugin names in `nav2_params.yaml`.

---

## 6. Map and demo tour

Map: `testbed_bringup/maps/testbed_world.{yaml,pgm}`, 405 x 400 cells at
0.05 m, origin `[-10.2, -9.94]`, so the covered area is 20.25 x 20.0 m.
`pixel (0,0)` is the top-left corner of the image, i.e. +y is up.

`send_goals.py` defaults to this tour, starting and ending at the spawn pose:

| # | Goal (x, y, yaw) | Free radius at goal | Shortest feasible leg |
| --- | --- | --- | --- |
| 1 | (0.00, −5.14, 0.00) | 3.48 m | 13.05 m |
| 2 | (9.00, −8.64, 1.57) | 0.80 m | 10.45 m |
| 3 | (−9.00, −8.64, −1.57) | 0.84 m | 19.41 m |
| 4 | (−9.00, 1.36, 0.00) | 0.60 m | 12.71 m |
| 5 | (9.00, 8.86, 0.00) | 0.95 m | 22.54 m |
| 6 | (0.00, 5.00, 3.14) | 2.80 m | 12.98 m |

"Free radius" is the distance from the goal cell to the nearest occupied cell in
the PGM. "Shortest feasible leg" is an 8-connected Dijkstra on the occupancy
grid with every cell closer than the 0.185 m inscribed radius to an obstacle
removed, computed offline with the same map the planner reads. It is a
*lower bound* on the distance the controller will drive, useful for estimating
run time (total ~91 m, i.e. ~5 min at 0.30 m/s before turns and recoveries), not
a substitute for a recorded run.

All six goals are also reachable with the stricter 0.284 m circumscribed radius
(total 91.9 m instead of 91.1 m), so they do not rely on the robot threading a
gap narrower than its own hull diagonal.

The legs are much longer than the straight-line distances because the test
world is a set of rooms and corridors, not an open plane; the planner has to go
around walls.

---

## 7. Tests

### Static suite (no ROS, runs in under a second)

```bash
cd ~/assignment_ws/src/<repo>/testbed_navigation
python3 -m pytest test/static -q
# or, inside a built workspace:
colcon test --packages-select testbed_navigation --ctest-args -R static
```

41 tests: 40 pass and 1 skips unless a sourced ROS environment provides the
`launch` Python package. They parse the repository as data and assert, among
other things:

- every runtime asset directory is in the install rules;
- all four packages call `ament_package()` and declare their exec dependencies;
- the map YAML points at a file that exists, and the PGM header, size and
  origin match the values the parameters assume;
- `wheel_separation` equals the tyre-centre distance re-derived from the STL
  meshes, and `base_footprint` sits at the axle midpoint;
- the URDF footprint encloses the body and tyre meshes;
- lidar min/max match AMCL's `laser_min_range`/`laser_max_range`;
- the inflation radius exceeds the inscribed radius, and the exponential cost
  at the 0.45 m bottleneck of the tightest demo route stays far below lethal;
- `planner_id` / `controller_id` in the behaviour tree exist in the parameter
  file, and every BT node type is listed in `plugin_lib_names`;
- the spawn pose in the bringup launch file matches AMCL's initial pose;
- `send_goals.py` is executable and its tour goals are on free cells.

The suite imports only the standard library (plus PyYAML); geometry helpers in
`test/static/geometry.py` read the binary STLs, the PGM and the xacro/URDF
directly. This is why a wrong mesh or map number fails in CI instead of after a
two-minute Gazebo launch.

### Runtime suite (needs ROS 2 + Nav2, no Gazebo)

```bash
colcon test --packages-select testbed_navigation \
  --ctest-args -R test_navigation_stack
```

It starts stage 1 and stage 3 with `use_sim_time:=false`, replaces Gazebo with
two static transforms (`map->odom`, `odom->base_footprint` at the spawn pose),
waits for `/map`, then calls `ComputePathToPose` from the spawn point to
(0, −5.14) and asserts a non-empty path whose poses lie inside the costmap. It
proves the wiring — QoS, lifecycle activation order, costmap subscription,
planner plugin — without physics.

---

## 8. Results

The offline geometry above is reproducible from the map alone. The runtime
numbers and visual captures below were recorded in a continuous staged Gazebo
Classic `11.10.2` + RViz run on ROS 2 Humble with `collision_monitor` active
(`use_collision_monitor:=true`):

![Staged Gazebo + RViz Navigation Tour](docs/evidence/demo.gif)

| Run | Goals reached | Total path | Recoveries | Max final XY error | Max final yaw error |
| --- | --- | --- | --- | --- | --- |
| `DEFAULT_TOUR` (6 goals, `440.5 s`, [demo.mp4](docs/evidence/demo.mp4)) | `6/6` | `90.60 m` | `7` | `0.098 m` | `0.099 rad` |
| AMCL offset recovery (`(0.50, 5.30, 0.35)` -> `(2.00, 5.00, 0.00)`, `11.5 s`) | `1/1` | `1.88 m` | `0` | `0.098 m` | `0.098 rad` |

Per-goal breakdown recorded in [docs/evidence/tour-results.txt](docs/evidence/tour-results.txt):

```text
#   goal (x, y, yaw)     ok   time s travel m recoveries err xy m err yaw
1   (0.00,-5.14,0.00)    yes     63.3    12.78         0    0.081   0.089
2   (9.00,-8.64,1.57)    yes     57.2    12.55         3    0.057   0.098
3   (-9.00,-8.64,-1.57)  yes    117.5    23.13         3    0.085   0.095
4   (-9.00,1.36,0.00)    yes     81.1    12.90         1    0.091   0.093
5   (9.00,8.86,0.00)     yes     77.0    19.58         0    0.098   0.099
6   (0.00,5.00,3.14)     yes     44.4     9.66         0    0.089   0.097

6/6 goals reached, 440.5 s total
```

AMCL offset recovery check (`(0, 5, 0)` Gazebo spawn, published `/initialpose` at
`(0.50, 5.30, 0.35 rad)`): `/amcl_pose` converged to `(0.4462, 5.2197, yaw 0.3091)`
before navigation and `(1.9283, 4.9445, yaw 0.1112)` on arrival at `(2.00, 5.00, 0.00)`.

Stage-by-stage captures in [docs/evidence/](docs/evidence/):
- [00-gazebo-spawn.png](docs/evidence/00-gazebo-spawn.png) — Gazebo + RViz spawn (`/odom`, `/scan`)
- [01-map.png](docs/evidence/01-map.png) — Stage 1 (`map_loader.launch.py`, `/map` `405x400 @ 0.05 m`)
- [02-localization.png](docs/evidence/02-localization.png) — Stage 2 (`localization.launch.py`, `/amcl` + `map -> base_footprint`)
- [03-navigation-single-goal.png](docs/evidence/03-navigation-single-goal.png) — Stage 3 (`navigation.launch.py`, costmaps + path on Goal 1)
- [04-tour.png](docs/evidence/04-tour.png) — Full `6/6` tour completion summary table
- [demo.mp4](docs/evidence/demo.mp4) (`720p`, `78.0 s`, H.264) | [demo.gif](docs/evidence/demo.gif) (`4.0 MB`) | [tour-results.txt](docs/evidence/tour-results.txt)

---

## 9. Problems hit, and what they were

- **The map loaded in the source tree but not after `colcon build`.** The map
  directory was simply not installed; `get_package_share_directory()` points at
  the install tree. Fixed (see the bugs file at the repository root), and the
  install rules are now asserted by a test.
- **AMCL never converged.** Two independent causes: `robot_state_publisher`
  stamped TF with wall-clock time while `/scan` carried simulated time, and the
  lidar was capped at 1.5 m, so most of the map was invisible. Both are fixed;
  the laser limits are now cross-checked between URDF and AMCL params.
- **The robot curved during in-place turns.** `wheel_separation` did not match
  the tyre contact patches, and `base_footprint` was offset from the axle.
  Both were re-derived from the meshes rather than eyeballed.
- **The robot slipped and dragged its casters.** All six links used the same
  friction coefficient. Casters are now nearly frictionless, drive wheels
  grippy.
- **The planner produced paths that hugged walls.** A low inflation radius
  looks safe but lets NavFn graze corners the controller then clips. Raising it
  to 0.55 m and lowering the `BaseObstacle` critic weight gives centre-of-room
  paths that still fit the 0.85 m doorways.
- **The collision monitor stopped the robot permanently next to a wall.** A
  fixed stop polygon latches as soon as the robot is close to anything. The
  `approach` polygon forward-simulates the current command with the real
  footprint, so reversing or rotating away stays allowed.

---

## 10. Limitations

- The tour geometry is computed from the occupancy grid, not from a physics
  run. Gazebo wheel slip, controller tracking error and recoveries all add
  distance, so the recorded path will be longer than the table.
- The demo is tuned for this map and this robot. A different map needs a new
  map YAML and a fresh look at inflation versus doorway width; a different
  robot needs a new footprint and new velocity limits. Nothing in the package
  hard-codes the map path except the default launch argument.
- The runtime test does not drive the robot. Driving is validated by the
  capture run, which is inherently manual.
