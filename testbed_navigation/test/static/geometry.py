"""Pure-Python helpers shared by the static tests.

Nothing here imports ROS: the point is to be able to check the numbers in the
URDF, Gazebo plugins, map and Nav2 parameters with only the standard library
available, so a geometry mistake fails in a second instead of after a simulator
launch.
"""
import math
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path


# ---------------------------------------------------------------------------
# STL / mesh bounds
# ---------------------------------------------------------------------------
def stl_bounds(path, scale=0.001):
    """Axis-aligned bounds of a binary STL, in metres.

    The repository's meshes are millimetre CAD exports, hence the default
    ``scale``. Supports only the binary format, which is what the exporter
    produces; a text STL raises instead of silently returning nonsense.
    """
    data = Path(path).read_bytes()
    if data[:5] == b'solid' and b'facet' in data[:400]:
        raise ValueError(f'{path}: ASCII STL is not supported')
    triangles = struct.unpack('<I', data[80:84])[0]
    lo = [math.inf] * 3
    hi = [-math.inf] * 3
    for index in range(triangles):
        base = 84 + index * 50
        for vertex in range(3):
            xyz = struct.unpack('<3f', data[base + 12 + vertex * 12:
                                          base + 24 + vertex * 12])
            for axis, value in enumerate(xyz):
                lo[axis] = min(lo[axis], value * scale)
                hi[axis] = max(hi[axis], value * scale)
    return lo, hi


def transform_bounds(bounds, tx, ty, tz=0.0):
    """Translate mesh bounds into the parent frame."""
    lo, hi = bounds
    return ([lo[0] + tx, lo[1] + ty, lo[2] + tz],
            [hi[0] + tx, hi[1] + ty, hi[2] + tz])


# ---------------------------------------------------------------------------
# URDF / xacro scraping
# ---------------------------------------------------------------------------
def joint_origin(xacro_text, joint_name):
    """Return (x, y, z) of a joint's <origin>, or None if it has no origin."""
    tree = ET.fromstring(xacro_text)
    for joint in tree.findall('joint'):
        if joint.get('name') == joint_name:
            origin = joint.find('origin')
            if origin is None:
                return None
            return tuple(float(v) for v in origin.get('xyz').split())
    raise KeyError(joint_name)


def visual_origin(xacro_text, link_name):
    tree = ET.fromstring(xacro_text)
    for link in tree.findall('link'):
        if link.get('name') == link_name:
            visual = link.find('visual')
            if visual is None:
                return (0.0, 0.0, 0.0)
            origin = visual.find('origin')
            if origin is None:
                return (0.0, 0.0, 0.0)
            return tuple(float(v) for v in origin.get('xyz').split())
    raise KeyError(link_name)


def gazebo_value(gazebo_text, tag):
    """First <tag> text in a Gazebo plugin file, as a float."""
    match = re.search(rf'<{tag}>\s*([-+0-9.eE]+)\s*</{tag}>', gazebo_text)
    if match is None:
        raise KeyError(tag)
    return float(match.group(1))


def gazebo_all(gazebo_text, tag):
    return [float(m.group(1)) for m in
            re.finditer(rf'<{tag}>\s*([-+0-9.eE]+)\s*</{tag}>', gazebo_text)]


# ---------------------------------------------------------------------------
# PGM (P5) occupancy grid
# ---------------------------------------------------------------------------
def read_pgm(path):
    """Return (width, height, maxval, list of rows) for a binary PGM."""
    data = Path(path).read_bytes()
    tokens = []
    position = 0
    while len(tokens) < 4:
        while position < len(data) and data[position:position + 1].isspace():
            position += 1
        if data[position:position + 1] == b'#':
            while data[position:position + 1] not in (b'\n', b''):
                position += 1
            continue
        start = position
        while position < len(data) and not data[position:position + 1].isspace():
            position += 1
        tokens.append(data[start:position])
    position += 1  # single whitespace byte after maxval
    magic, width, height, maxval = tokens[0], int(tokens[1]), int(tokens[2]), int(tokens[3])
    if magic != b'P5':
        raise ValueError(f'{path}: expected binary P5, got {magic!r}')
    pixels = data[position:position + width * height]
    if len(pixels) != width * height:
        raise ValueError(f'{path}: truncated pixel data')
    rows = [pixels[r * width:(r + 1) * width] for r in range(height)]
    return width, height, maxval, rows


def pixel_to_world(pixel, origin, resolution):
    """PGM column/row -> map-frame (x, y). Row 0 is the top, i.e. +y."""
    return (origin[0] + (pixel[0] + 0.5) * resolution,
            origin[1] + (pixel[1] + 0.5) * resolution)


def world_to_pixel(xy, origin, resolution):
    return (int(math.floor((xy[0] - origin[0]) / resolution)),
            int(math.floor((xy[1] - origin[1]) / resolution)))


def is_free(rows, pixel, threshold=250):
    """Occupied = 0, unknown = 205, free = 254 in this map's PGM."""
    col, row = pixel
    if row < 0 or row >= len(rows) or col < 0 or col >= len(rows[0]):
        return False
    return rows[row][col] >= threshold


def clearance_is_free(rows, xy, origin, resolution, radius):
    """True when every cell within ``radius`` of ``xy`` is free.

    Used to check that a goal is far enough from a wall for the robot's
    inscribed radius. Sampling the disc is enough here: the grid is 0.05 m and
    the check runs on a handful of points.
    """
    centre = world_to_pixel(xy, origin, resolution)
    span = int(math.ceil(radius / resolution))
    for dy in range(-span, span + 1):
        for dx in range(-span, span + 1):
            if math.hypot(dx, dy) * resolution > radius:
                continue
            if not is_free(rows, (centre[0] + dx, centre[1] + dy)):
                return False
    return True
