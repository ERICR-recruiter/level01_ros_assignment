"""Sensor, frame and map checks shared by the URDF, AMCL and the costmaps.

These are the numbers that only matter *across* two files: the lidar range in
``testbed.gazebo`` versus ``amcl_params.yaml``, the spawn pose in the bringup
launch file versus AMCL's initial pose, and the tour goals in ``send_goals.py``
versus the occupancy grid. Each pair is individually plausible and collectively
wrong when they disagree.
"""
import math
import re
from pathlib import Path

import pytest
import yaml

from geometry import (clearance_is_free, gazebo_all, gazebo_value, is_free,
                      read_pgm, world_to_pixel)

REPO = Path(__file__).resolve().parents[3]
DESCRIPTION = REPO / 'testbed_description'
NAV = REPO / 'testbed_navigation'

GAZEBO = (DESCRIPTION / 'urdf' / 'testbed.gazebo').read_text()
PARAMS = yaml.safe_load((NAV / 'config' / 'nav2_params.yaml').read_text())
AMCL = yaml.safe_load((NAV / 'config' / 'amcl_params.yaml').read_text())


def footprint_polygon():
    text = PARAMS['global_costmap']['global_costmap']['ros__parameters']['footprint']
    return yaml.safe_load(text)


# ---------------------------------------------------------------------------
# Sensors
# ---------------------------------------------------------------------------
def test_lidar_range_is_the_real_sensor_range():
    minimum, maximum = gazebo_all(GAZEBO, 'min')[0], gazebo_all(GAZEBO, 'max')[0]
    assert (minimum, maximum) == (pytest.approx(0.10), pytest.approx(12.0))
    # A 1.5 m cap (a starter value) cannot see across this map.
    assert maximum > 10.0


def test_amcl_uses_the_sensor_limits_and_beam_count():
    params = AMCL['amcl']['ros__parameters']
    assert params['laser_min_range'] == pytest.approx(gazebo_all(GAZEBO, 'min')[0])
    assert params['laser_max_range'] == pytest.approx(gazebo_all(GAZEBO, 'max')[0])
    assert params['max_beams'] <= int(gazebo_value(GAZEBO, 'samples'))


def test_amcl_starts_at_the_spawn_pose():
    params = AMCL['amcl']['ros__parameters']
    assert params['set_initial_pose'] is True
    assert params['initial_pose']['x'] == pytest.approx(0.0)
    assert params['initial_pose']['y'] == pytest.approx(5.0)

    spawn = (REPO / 'testbed_bringup' / 'launch' /
             'testbed_full_bringup.launch.py').read_text()
    match = re.search(r'"spawn_y",\s*default_value="([-0-9.]+)"', spawn)
    assert match, 'spawn_y launch argument not found'
    assert float(match.group(1)) == pytest.approx(params['initial_pose']['y'])


def test_amcl_frames_match_the_rest_of_the_stack():
    params = AMCL['amcl']['ros__parameters']
    assert params['base_frame_id'] == 'base_footprint'
    assert params['odom_frame_id'] == 'odom'
    assert params['global_frame_id'] == 'map'
    for node in ('global_costmap', 'local_costmap'):
        body = PARAMS[node][node]['ros__parameters']
        assert body['robot_base_frame'] == params['base_frame_id']


def test_bt_navigator_and_costmaps_share_one_base_frame():
    bt = PARAMS['bt_navigator']['ros__parameters']['robot_base_frame']
    amcl = AMCL['amcl']['ros__parameters']['base_frame_id']
    assert bt == amcl


# ---------------------------------------------------------------------------
# Map
# ---------------------------------------------------------------------------
def map_data():
    yaml_path = REPO / 'testbed_bringup' / 'maps' / 'testbed_world.yaml'
    meta = yaml.safe_load(yaml_path.read_text())
    width, height, maxval, rows = read_pgm(yaml_path.parent / meta['image'])
    return meta, width, height, maxval, rows


def tour_goals():
    """Goal list straight out of the helper script, so the two cannot drift."""
    text = (NAV / 'scripts' / 'send_goals.py').read_text()
    block = re.search(r'DEFAULT_TOUR = \[(.*?)\]', text, re.S).group(1)
    return [tuple(float(v) for v in match)
            for match in re.findall(r'\(([-0-9.]+),\s*([-0-9.]+),\s*([-0-9.]+)\)', block)]


def test_map_metadata_is_consistent():
    meta, width, height, maxval, _ = map_data()
    assert meta['resolution'] == pytest.approx(0.05)
    assert maxval == 255
    assert (width, height) == (405, 400)
    # World spans 20.25 m x 20.0 m and the map must cover the play area.
    assert width * meta['resolution'] >= 20.0
    assert height * meta['resolution'] >= 20.0


def test_every_goal_is_reachable_with_the_robot_width():
    """Free cell plus a free disc of the inscribed radius around it.

    A goal in a wall pocket still returns "success" from the planner (NavFn
    snaps to the nearest free cell) but the controller then cannot reach it.
    """
    meta, _, _, _, rows = map_data()
    origin = meta['origin'][:2]
    resolution = meta['resolution']
    inscribed = max(abs(p[0]) for p in footprint_polygon())

    goals = tour_goals()
    assert len(goals) >= 5
    for x, y, _ in goals:
        pixel = world_to_pixel((x, y), origin, resolution)
        assert is_free(rows, pixel), f'goal ({x}, {y}) is inside an obstacle'
        assert clearance_is_free(rows, (x, y), origin, resolution, inscribed), \
            f'goal ({x}, {y}) is closer than {inscribed} m to an obstacle'


def test_spawn_pose_is_free():
    meta, _, _, _, rows = map_data()
    origin = meta['origin'][:2]
    resolution = meta['resolution']
    assert clearance_is_free(rows, (0.0, 5.0), origin, resolution, 0.30)


def test_map_origin_puts_the_world_frame_and_map_frame_together():
    """AMCL's initial pose is the Gazebo spawn pose only if the two frames agree."""
    meta, _, _, _, _ = map_data()
    # 405 * 0.05 = 20.25 m wide, origin -10.2 -> -10.2 .. 10.05
    assert meta['origin'][0] == pytest.approx(-10.2, abs=0.001)
    assert meta['origin'][1] == pytest.approx(-9.94, abs=0.001)
