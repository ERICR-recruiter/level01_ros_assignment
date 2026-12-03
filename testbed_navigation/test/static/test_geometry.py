"""Geometry checks that tie the URDF, the Gazebo plugins and the Nav2 config together.

The bug these guard against is a silent unit or frame mismatch. Nothing crashes
when ``wheel_separation`` is 0.35 while the CAD says 0.376: the robot just drives
slightly wrong, AMCL fights the odometry, and the error is blamed on the planner.
"""
import math
from pathlib import Path

import pytest
import yaml

from geometry import (gazebo_value, joint_origin, stl_bounds, transform_bounds,
                      visual_origin)

REPO = Path(__file__).resolve().parents[3]
DESCRIPTION = REPO / 'testbed_description'
NAV = REPO / 'testbed_navigation'

XACRO = (DESCRIPTION / 'urdf' / 'testbed.xacro').read_text()
GAZEBO = (DESCRIPTION / 'urdf' / 'testbed.gazebo').read_text()
PARAMS = yaml.safe_load((NAV / 'config' / 'nav2_params.yaml').read_text())
AMCL = yaml.safe_load((NAV / 'config' / 'amcl_params.yaml').read_text())

# The footprint, in base_footprint coordinates, that the CAD actually occupies.
BODY = stl_bounds(DESCRIPTION / 'meshes' / 'base_link.stl')
LEFT_WHEEL = stl_bounds(DESCRIPTION / 'meshes' / 'left_wheel_1.stl')
RIGHT_WHEEL = stl_bounds(DESCRIPTION / 'meshes' / 'right_wheel_1.stl')


# Which joint mounts each mesh-bearing link, so mesh -> link -> base_footprint
# can be composed without a transform tree.
LINK_JOINTS = {
    'base_link': 'fixed_base_joint',
    'left_wheel_1': 'left_wheel_joint',
    'right_wheel_1': 'right_wheel_joint',
}


def footprint_in_base_link(bounds, link):
    """Bounds of a mesh mounted on ``link``, expressed in base_footprint.

    URDF composes two translations: the visual origin takes the mesh from its
    own CAD frame into the link frame, and the joint origin takes the link frame
    into its parent. Wheels hang off ``base_link``, which then hangs off
    ``base_footprint``; ``fixed_base_joint`` is that final hop.
    """
    lo, hi = transform_bounds(bounds, *visual_origin(XACRO, link))
    if link != 'base_link':
        joint = joint_origin(XACRO, LINK_JOINTS[link])
        lo, hi = transform_bounds((lo, hi), joint[0], joint[1], joint[2])
    base = joint_origin(XACRO, 'fixed_base_joint')
    return transform_bounds((lo, hi), base[0], base[1], base[2])


def footprint_polygon():
    text = PARAMS['global_costmap']['global_costmap']['ros__parameters']['footprint']
    return yaml.safe_load(text)


# ---------------------------------------------------------------------------
# Drive train
# ---------------------------------------------------------------------------
def test_wheel_separation_matches_the_cad():
    """0.376 m is the distance between the two tyre centres, not the joint origins.

    The joint origins are 0.346 m apart because the left and right wheel meshes
    are mounted with different lateral offsets. Gazebo needs the distance the
    wheels actually touch the ground at, so it has to come from the meshes.
    """
    left = footprint_in_base_link(LEFT_WHEEL, 'left_wheel_1')
    right = footprint_in_base_link(RIGHT_WHEEL, 'right_wheel_1')
    left_centre = 0.5 * (left[0][1] + left[1][1])
    right_centre = 0.5 * (right[0][1] + right[1][1])
    measured = left_centre - right_centre

    configured = gazebo_value(GAZEBO, 'wheel_separation')
    assert measured == pytest.approx(0.376, abs=0.002)
    assert configured == pytest.approx(measured, abs=0.002)


def test_wheel_diameter_matches_the_mesh():
    lo, hi = LEFT_WHEEL
    assert gazebo_value(GAZEBO, 'wheel_diameter') == pytest.approx(hi[2] - lo[2], abs=0.002)


def test_base_footprint_sits_on_the_axle_midpoint():
    """base_footprint must be the rotation centre, or in-place turns translate."""
    joint = joint_origin(XACRO, 'fixed_base_joint')
    assert joint[2] == pytest.approx(0.0, abs=1e-9)

    left = footprint_in_base_link(LEFT_WHEEL, 'left_wheel_1')
    right = footprint_in_base_link(RIGHT_WHEEL, 'right_wheel_1')
    mid_y = 0.5 * (0.5 * (left[0][1] + left[1][1]) +
                   0.5 * (right[0][1] + right[1][1]))
    assert mid_y == pytest.approx(0.0, abs=0.002)


# ---------------------------------------------------------------------------
# Footprint
# ---------------------------------------------------------------------------
def test_footprint_is_symmetric_and_centred():
    polygon = footprint_polygon()
    assert len(polygon) == 4
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    assert min(xs) == pytest.approx(-max(xs))
    assert min(ys) == pytest.approx(-max(ys))


def test_footprint_encloses_the_body_and_the_tyres():
    polygon = footprint_polygon()
    half_x = max(abs(p[0]) for p in polygon)
    half_y = max(abs(p[1]) for p in polygon)

    for bounds in (footprint_in_base_link(BODY, 'base_link'),
                   footprint_in_base_link(LEFT_WHEEL, 'left_wheel_1'),
                   footprint_in_base_link(RIGHT_WHEEL, 'right_wheel_1')):
        lo, hi = bounds
        assert max(abs(lo[0]), abs(hi[0])) <= half_x + 1e-9
        assert max(abs(lo[1]), abs(hi[1])) <= half_y + 1e-9


def test_both_costmaps_use_the_same_footprint():
    global_fp = PARAMS['global_costmap']['global_costmap']['ros__parameters']['footprint']
    local_fp = PARAMS['local_costmap']['local_costmap']['ros__parameters']['footprint']
    assert global_fp == local_fp


def test_inflation_radius_covers_the_robot_but_not_the_doorways():
    """Inflation must be measured in the same units as the footprint.

    The inflation layer assigns the lethal-adjacent cost 253 only within the
    inscribed radius; beyond that the cost decays exponentially. So a large
    radius does not block a doorway: it only makes the middle of the gap more
    expensive, which is exactly the bias wanted here. Two things must hold:
    the radius must exceed the inscribed radius (otherwise the robot's corners
    are planned through walls), and the middle of the narrowest doorway must
    still be cheap enough for NavFn not to treat it as an obstacle.
    """
    params = PARAMS['global_costmap']['global_costmap']['ros__parameters']
    radius = params['inflation_layer']['inflation_radius']
    scaling = params['inflation_layer']['cost_scaling_factor']

    polygon = footprint_polygon()
    inscribed = min(max(abs(p[0]) for p in polygon), max(abs(p[1]) for p in polygon))
    assert radius >= inscribed

    # Verified against the occupancy grid: the tightest point of any demo route
    # has 0.45 m between the robot centre line and the nearest wall.
    bottleneck = 0.45
    cost = 252.0 * math.exp(-scaling * (bottleneck - inscribed))
    assert cost < 200.0, f'cost {cost:.0f} at the bottleneck is too close to lethal'

