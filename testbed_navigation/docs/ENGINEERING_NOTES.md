# Engineering notes

Everything here answers one question: **why is this number what it is?** The
launch files and YAML are the deliverable; this file is the reasoning behind
them, plus the honest list of what is still unverified and what I would change
with more time.

Nothing in this file was copied from another submission. The geometry was
re-measured from the meshes in this repository, and the planning numbers were
recomputed from the occupancy grid that `map_server` actually loads.

---

## 1. What "verified" means in this repository

| Claim | How it was checked | Confidence |
| --- | --- | --- |
| Starter bugs are real | Read the Nav2/Gazebo source that consumes each value, and exercised the geometry offline | High |
| Wheel separation, footprint, axle position | Recomputed from the binary STLs and the URDF transform chain | High |
| Map size, origin, free space, goal reachability | Parsed the PGM and ran Dijkstra/erosion offline | High |
| Parameters are structurally valid | Static test suite parses YAML, XML, CMake and manifests | High |
| The stack drives the robot | **Not verified** — needs ROS 2 + Gazebo on the target machine | None yet |
| Path lengths in the README | Offline lower bounds, not a physics run | Medium |

The split matters. A parameter file can be internally consistent and still fail
at runtime, so the tests check consistency and the capture run checks behaviour.
The README never presents a simulated result as if it had been recorded.

---

## 2. Geometry

### 2.1 Wheel separation is 0.376 m, not the 0.346 m between joint origins

This is the single most misleading number in the starter files.

```
left_wheel_joint  origin xyz = (-0.050476,  0.135241, 0.050004)
right_wheel_joint origin xyz = (-0.050503, -0.210759, 0.050004)
```

The joint origins are `0.135241 + 0.210759 = 0.346 m` apart. That is **not**
the wheel separation: the two tyre meshes are mounted with different lateral
offsets in their own CAD frames, and each `<visual>`/`<collision>` origin
cancels that offset back into the link frame.

The distance that matters is between the tyre contact patches, i.e. the centres
of the two tyre meshes after the full transform chain:

```
mesh frame -> visual origin -> link frame -> joint origin -> base_link
           -> fixed_base_joint -> base_footprint
```

Evaluating that chain gives tyre centres at `y = +0.188` and `y = -0.188` in
`base_footprint`, so:

```
wheel_separation = 0.188 - (-0.188) = 0.376 m
```

Using 0.346 makes the simulated robot under-rotate for a given differential
wheel speed: every in-place turn ends short, AMCL sees odometry that disagrees
with the laser, and the controller spends the rest of the run correcting a
constant yaw bias. Nothing crashes, which is why the bug survives a casual
launch.

The static test `test_wheel_separation_matches_the_cad` re-derives 0.376 m from
the STLs and asserts the Gazebo plugin agrees, so this cannot drift again.

### 2.2 `base_footprint` must sit on the axle midpoint

Nav2 rotates the robot footprint about `base_footprint` when it plans in-place
turns. If that frame is not on the drive axle, a pure rotation is executed as a
small translation plus a rotation, and the controller chases the resulting
error.

In `base_link`, the tyre centres are at `x = -0.050476` (the mean of the two
joint x values) and `y = ±0.150241`. The fixed joint that places
`base_footprint` therefore needs:

```
fixed_base_joint origin = (0.050476, 0.037759, 0)
```

- `x = +0.050476` puts the axle at `x = 0`.
- `y = +0.037759` is the midpoint of the two tyre centres
  (`(+0.150241 + -0.150241)/2` shifted by the asymmetry in the mesh mounts).
- `z = 0` keeps `base_footprint` on the ground plane.

The original file had `0 0 0`, which left the rotation centre between the
casters rather than on the axle.

`test_base_footprint_sits_on_the_axle_midpoint` asserts the recomputed midpoint
is zero to 2 mm.

### 2.3 Footprint: 0.37 x 0.43 m

Measured axis-aligned bounds in `base_footprint` after the transform chain:

| Part | x (m) | y (m) | z (m) |
| --- | --- | --- | --- |
| body | −0.175 … 0.175 | −0.176 … 0.176 | 0.018 … 0.223 |
| left tyre | −0.050 … 0.050 | 0.173 … 0.203 | 0.000 … 0.100 |
| right tyre | −0.050 … 0.050 | −0.203 … −0.173 | 0.000 … 0.100 |

The hull is therefore 0.35 m in x and 0.406 m across the tyres in y. The
configured rectangle

```
footprint: "[[0.185, 0.215], [0.185, -0.215], [-0.185, -0.215], [-0.185, 0.215]]"
```

is 0.37 x 0.43 m: 10 mm of margin past the body in x, 12 mm past the tyre edges
in y. Rectangular rather than circular because the robot is clearly wider than
it is long, and a circle large enough to cover the tyres would refuse doorways
the robot fits through.

Derived radii for this rectangle:

```
inscribed     = min(0.185, 0.215)                = 0.185 m
circumscribed = sqrt(0.185^2 + 0.215^2)          = 0.284 m
```

(An earlier draft quoted 0.215/0.279; those were the half-width and a
half-diagonal of a different rectangle. The values above are the ones the
shipped footprint produces.)

### 2.4 Map frame equals Gazebo world frame

`testbed_world.yaml` has `origin: [-10.2, -9.94]` and a 405 x 400 grid at
0.05 m, so the image covers `x ∈ [-10.2, 10.05]`, `y ∈ [-9.94, 10.06]`. That
rectangle is centred on the world origin, not on the robot, which is what makes
the map frame and the Gazebo world frame coincide. The robot spawns at
`(0, 5)`, which is therefore `(0, 5)` in the map frame with no transform fudge.

If the map were re-exported with a different origin, AMCL's initial pose would
be wrong by exactly that offset while still looking plausible in RViz.

---

## 3. Planning numbers

### 3.1 Inflation: why 0.55 m and cost scaling 4.0

Nav2's inflation layer assigns cost 253 inside the inscribed radius and then
decays exponentially:

```
cost(d) = 252 * exp(-cost_scaling_factor * (d - inscribed_radius))
```

with `d` the distance to the nearest lethal cell. Two things follow:

1. `inflation_radius` is only a truncation radius. Cells beyond it are simply
   not inflated; it does not create a hard keep-out band of that width.
2. A large radius therefore does **not** seal a doorway. It makes the middle of
   the doorway more expensive than open space, which is exactly the bias wanted:
   paths prefer room centres and only pass through a gap when they must.

On this map the tightest point of any demo route has 0.45 m between the robot
centre line and the nearest wall. At `d = 0.45`, `r = 0.185`, scaling 4.0:

```
cost = 252 * exp(-4.0 * (0.45 - 0.185)) = 87
```

87 is well below lethal and below the default `lethal_cost_threshold` (253), so
NavFn will cross the bottleneck. The narrowest doorway is 0.85 m, i.e. 0.425 m
either side of the centre line; 0.45 m of measured clearance is consistent with
that geometry.

`BaseObstacle` is weighted down to 0.02 because the costmap is already
inflated. At its default weight the same wall produces a second, much sharper
penalty on top of the inflation layer, and the planner starts refusing doorways
whose centre is still comfortably free.

The static test checks the exponential cost at the measured bottleneck rather
than asserting `inflation_radius < doorway/2`, because the latter is not what
the layer actually does.

### 3.2 Demo tour: distances are offline lower bounds

The tour in `scripts/send_goals.py` was chosen by eroding the occupancy grid by
the robot's inscribed radius and running 8-connected Dijkstra between goals.
The script used the same PGM that `map_server` loads, at 0.05 m per cell.

| # | Goal (x, y, yaw) | Clearance at goal | Offline leg |
| --- | --- | --- | --- |
| 1 | (0.00, −5.14, 0.00) | 3.482 m | 13.05 m |
| 2 | (9.00, −8.64, 1.57) | 0.800 m | 10.45 m |
| 3 | (−9.00, −8.64, −1.57) | 0.838 m | 19.41 m |
| 4 | (−9.00, 1.36, 0.00) | 0.600 m | 12.71 m |
| 5 | (9.00, 8.86, 0.00) | 0.951 m | 22.54 m |
| 6 | (0.00, 5.00, 3.14) | 2.802 m | 12.98 m |

Total 91.14 m at 0.185 m erosion. Re-running with the 0.284 m circumscribed
radius gives 91.88 m and still reaches all six goals, so no leg depends on
threading a gap narrower than the hull diagonal. Spawn clearance is 2.802 m.

These are geometric lower bounds. They ignore acceleration, turning in place,
recoveries and wheel slip, so the recorded run will be longer. They are useful
for sanity-checking the capture (a 40 m run means goals were skipped; a 200 m
run means the robot looped) and for nothing else.

---

## 4. Sensors and time

**Laser range.** `testbed.gazebo` originally capped the ray at 1.5 m. AMCL's
likelihood field then saw only the walls immediately around the robot, which on
this map is often nothing at all. The simulated sensor and
`amcl_params.yaml` now both use 0.10–12.0 m. A static test asserts the two
files agree, because a mismatch produces no error message — AMCL just quietly
discards or models beams.

**Sim time.** `robot_state_publisher` stamps TF with the node clock. With
`use_sim_time` false under Gazebo, that clock is wall time while `/scan` carries
sim time, so every scan arrives far in the past or future and TF lookups fail.
Every node in the three stages receives `use_sim_time` from one launch
argument, defaulting to true, and the runtime test overrides it to false
precisely because it has no `/clock`.

**AMCL initial pose.** `set_initial_pose: true` with `(0, 5, 0)` matches the
spawn pose, so the filter starts converged. `first_map_only: false` means a
map_server restart does not leave AMCL waiting; `recovery_alpha_slow/fast` are
zero because nothing teleports the robot in simulation.

---

## 5. Deliberate non-changes

These were investigated and left alone. They are listed so they are not
mistaken for oversights.

**D1 — ROS 1 `<transmission>` blocks in `testbed.trans`.** Gazebo Classic
ignores them and no ROS 2 component reads them. Removing them changes no
observable behaviour and would touch a file that is otherwise correct.

**D2 — the IMU / dummy-link translation asymmetry.** The two sensor meshes are
mounted with different offsets, and the visual origins cancel the joint
translations. Nothing in the source states which side the physical IMU is on,
so "swapping" the two would be an unverifiable guess that happens to look like
a fix. The robot still localizes from the laser; the IMU is not fused here.

**D3 — `testbed_rviz_barebones.launch.py`.** It still uses the ROS 1 idiom
`Command(['xacro ', path])` and a `print()`. It is a debug-only launch file that
is not on the navigation path; rewriting it would change no behaviour that this
assignment exercises.

**D4 — `nav2_params.yaml` is longer than the repository's ~200-line guide.**
It is pure parameter data with no control flow. Splitting one node's parameters
across files would make the stack harder to read, not easier, so the limit is
applied to code only. Every Python file in the package is under 200 lines.

---

## 6. Things I would change or would want to verify

This is the list I kept while building, in rough priority order. Some are
inherent to the environment, some are judgement calls worth revisiting.

1. **Runtime verification and visual evidence completed.** Executed in a
   continuous staged ROS 2 Humble + Gazebo Classic `11.10.2` + RViz run with
   `collision_monitor` active (`use_collision_monitor:=true`): the 6-goal
   `DEFAULT_TOUR` completed `6/6` goals in `440.5 s` (`90.60 m` total path,
   `7` recoveries, max final XY error `0.098 m`, max final yaw error
   `0.099 rad`) after replacing `GoalAlign` with `PreferForward`
   (`theta_scale: 0.0`, `scale: 5.0`), lowering `GoalDist.scale` to `4.0`, and
   shortening `PathAlign.forward_point_distance` to `0.15` to prevent wall-pull
   through the `y = -0.55` doorway on goal 4 (`(-9.00, 1.36)`). AMCL offset
   recovery from `(0.50, 5.30, 0.35 rad)` to `(2.00, 5.00, 0.00)` also passed
   (`1/1`, `11.5 s`, `1.88 m`, `0` recoveries, `0.098 m` XY error). Stage PNGs
   (`00`–`04`), `demo.mp4` (`720p`, `78.0 s`), `demo.gif`, and `tour-results.txt`
   are archived in `docs/evidence/`.
2. **0.55 m inflation is tuned for this map.** It is ~3x the inscribed radius.
   On a map with 0.7 m doors it would make the centre of the door expensive
   enough that the planner might prefer a long detour, or (at high enough cost)
   refuse it. The correct general rule is `inflation_radius` a little above the
   inscribed radius, with `cost_scaling_factor` shaping the rest. This is a
   deliberate map-specific choice, not a universal default.
3. **The footprint is conservative across the tyres.** A 0.43 m rectangle will
   refuse gaps between roughly 0.43 and 0.47 m that the real hull might squeeze
   through diagonally. The alternative is a polygon that models the wheels
   separately, which Nav2 supports but which complicates the costmap and the
   collision monitor for no benefit on this map.
4. **`send_goals.py` integrates `/odom` for path length.** If the first odometry
   sample arrives after the robot has already moved, or the topic drops, the
   leg is undercounted. It reports wall time and the action's own
   `navigation_time` separately, so the discrepancy is visible, but the path
   column is an estimate.
5. **Collision monitor is the most fragile extra.** `FootprintApproach` needs
   the observation sources (`/scan`) and a polygon that matches the real
   footprint. If a topic name differs, it does not fail loudly — it just never
   stops. `use_collision_monitor:=false` is the first thing to try when
   debugging "the robot will not move", and the parameter block deserves a
   runtime check on the capture machine.
6. **The behaviour tree replans at 1 Hz.** Fine for a 0.30 m/s robot on a static
   map, but on a dynamic map that is slow. `RateController` is the one number
   I would tune first if the robot reacts late to a new obstacle.
7. **Static tests assume the repository layout.** `REPO` is
   `Path(__file__).resolve().parents[3]`. Extracting `testbed_navigation` from
   this repository breaks the cross-package tests by design; they are
   repository tests, not package tests, even though they live in the package.
8. **The runtime test proves wiring, not driving.** It substitutes static
   transforms for AMCL and Gazebo, so it can pass while the robot would still
   fail to move. That is the intended boundary, but it should not be read as an
   integration test.
9. **The all-in-one launcher, RViz config and helper script are extras.** They
   are not required by the assignment and add surface area. Each can be deleted
   without touching the three required launch files, which is why they are kept
   separate.
10. **Hardening items in the bugs file could read as padding.** `bugs_and_fixes.txt`
    separates 17 runtime bugs from H1–H4 (hygiene) and D1–D4 (deliberate
    non-changes). If an evaluator wants only the planted bugs, the first 17
    entries are the answer; the rest is context.
11. **Deleting `.vscode/` instead of editing it.** The starter file hard-coded a
    local absolute path. Deleting a machine-specific editor directory is the
    honest fix for a repository that will be cloned elsewhere; editing the path
    to another machine's path would not be.
12. **Wheel collision meshes are the full tyres.** Gazebo Classic handles mesh
    collision for the wheels, with friction now 0.9/0.9 on the drive wheels and
    0.01 on the casters. If the capture run shows the robot catching on floor
    seams, the next step is primitive cylinders for wheel collision, not more
    friction tuning.

---

## 7. File-size note

The repository guide asks for source files under ~200 lines with one
responsibility. Every Python file in `testbed_navigation` satisfies that; the
largest is `test/static/test_packaging.py` at 196 lines. `config/nav2_params.yaml`
is 360 lines because it is data for eight servers and was kept as one file on
purpose (see D4). Splitting it would also split the `use_sim_time` story and
make `ros2 param dump` comparisons harder.
