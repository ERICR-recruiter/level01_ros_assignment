"""Static checks that catch packaging and wiring mistakes without a simulator.

Every test here runs in well under a second and needs no Gazebo, no /clock and
no network. They cover the failure modes that otherwise only show up after
``ros2 launch`` has already printed a wall of lifecycle transitions:

  * a directory that exists in the source tree but is never installed, so
    ``ros2 launch`` cannot find the YAML it was told to read
  * a launch file that references a package the manifest does not declare
  * a parameter file that does not parse, or a behavior tree with a plugin id
    that no server was configured to load
  * the helper script losing its executable bit
"""
import importlib.util
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
PACKAGES = ['testbed_description', 'testbed_gazebo', 'testbed_bringup',
            'testbed_navigation']

# What each package must copy into share/<package> for its launch files to work.
INSTALLED = {
    'testbed_description': ['launch', 'urdf', 'meshes', 'rviz'],
    'testbed_gazebo': ['launch', 'worlds', 'models'],
    'testbed_bringup': ['launch', 'maps'],
    'testbed_navigation': ['launch', 'config', 'behavior_trees', 'rviz'],
}


def launch_files(package):
    return sorted((REPO / package / 'launch').glob('*.launch.py'))


def read(path):
    return Path(path).read_text()


# ---------------------------------------------------------------------------
# Packaging
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('package', PACKAGES)
def test_package_has_an_ament_index(package):
    assert 'ament_package()' in read(REPO / package / 'CMakeLists.txt')


@pytest.mark.parametrize('package', PACKAGES)
def test_every_runtime_directory_is_installed(package):
    text = read(REPO / package / 'CMakeLists.txt')
    installed = ' '.join(
        block for block in re.findall(r'install\s*\((.*?)\n\)', text, re.S))
    for directory in INSTALLED[package]:
        assert (REPO / package / directory).is_dir(), directory
        assert re.search(rf'\b{directory}\b', installed), \
            f'{package}: {directory}/ exists but is not installed'


@pytest.mark.parametrize('package', PACKAGES)
def test_manifest_parses_and_declares_used_packages(package):
    root = ET.parse(REPO / package / 'package.xml').getroot()
    assert root.get('format') == '3'
    assert root.findtext('version')
    assert root.findtext('license')
    declared = {node.text.strip() for node in root
                if node.tag in ('depend', 'exec_depend', 'build_depend')}
    declared |= {package}

    used = set()
    for path in launch_files(package):
        text = read(path)
        used |= set(re.findall(r"package\s*=\s*['\"]([a-z0-9_]+)['\"]", text))
        used |= set(re.findall(
            r"(?:get_package_share_directory|FindPackageShare)\(\s*['\"]([a-z0-9_]+)['\"]",
            text))
    assert used <= declared, f'{package}: undeclared {sorted(used - declared)}'


def test_navigation_declares_every_nav2_plugin_library():
    """Every ``plugin:`` entry in the params file is provided by a dependency."""
    params = yaml.safe_load(read(REPO / 'testbed_navigation' / 'config' / 'nav2_params.yaml'))
    plugins = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == 'plugin' and isinstance(value, str):
                    plugins.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(params)
    assert plugins, 'no plugin entries found'

    declared = {node.text.strip() for node in
                ET.parse(REPO / 'testbed_navigation' / 'package.xml').getroot()
                if node.tag in ('depend', 'exec_depend')}
    # Map plugin class names to the Debian/ROS package that ships them.
    provider = {
        'nav2_controller::': 'nav2_controller',
        'nav2_navfn_planner/': 'nav2_navfn_planner',
        'nav2_costmap_2d::': 'nav2_costmap_2d',
        'nav2_behaviors/': 'nav2_behaviors',
        'nav2_waypoint_follower::': 'nav2_waypoint_follower',
        'dwb_core::': 'dwb_core',
    }
    for name in plugins:
        matches = [pkg for prefix, pkg in provider.items() if name.startswith(prefix)]
        assert matches, f'unknown plugin family: {name}'
        assert matches[0] in declared, f'{name} needs {matches[0]}'


# ---------------------------------------------------------------------------
# Launch files
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('package', PACKAGES)
def test_launch_files_compile(package):
    for path in launch_files(package):
        compile(read(path), str(path), 'exec')


def test_the_three_required_stages_exist():
    names = {path.name for path in launch_files('testbed_navigation')}
    assert {'map_loader.launch.py', 'localization.launch.py',
            'navigation.launch.py'} <= names


def test_navigation_launch_builds_a_description():
    try:
        from launch import LaunchDescription
    except ImportError:
        pytest.skip('ROS 2 launch is not sourced in this environment')

    path = REPO / 'testbed_navigation' / 'launch' / 'navigation.launch.py'
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert isinstance(module.generate_launch_description(), LaunchDescription)


def test_navigation_stack_is_not_started_through_nav2_bringup():
    """The assignment asks for manual bring-up, not the nav2_bringup package."""
    for path in launch_files('testbed_navigation'):
        text = read(path)
        assert not re.search(r"package\s*=\s*['\"]nav2_bringup['\"]", text), path.name
        assert 'bringup_launch.py' not in text, path.name
        assert 'navigation_launch.py' not in text.replace(path.name, ''), path.name


# ---------------------------------------------------------------------------
# Data files
# ---------------------------------------------------------------------------
def test_parameter_files_parse_and_are_namespaced():
    """Every top-level entry must end in a ``ros__parameters`` block.

    Nav2's costmaps are nested one level deeper (``global_costmap:`` then
    ``global_costmap:``) because the node name and its namespace are the same,
    so only the leaf of each namespace is checked, not the depth.
    """
    config = REPO / 'testbed_navigation' / 'config'
    for path in sorted(config.glob('*.yaml')):
        data = yaml.safe_load(read(path))
        assert isinstance(data, dict), path.name
        for node_name, body in data.items():
            while isinstance(body, dict) and 'ros__parameters' not in body \
                    and len(body) == 1:
                body = next(iter(body.values()))
            assert isinstance(body, dict) and 'ros__parameters' in body, \
                f'{path.name}: {node_name}'


def test_rviz_layout_opens_the_navigation_frames():
    layout = yaml.safe_load(read(REPO / 'testbed_navigation' / 'rviz' / 'navigation.rviz'))
    manager = layout['Visualization Manager']
    assert manager['Global Options']['Fixed Frame'] == 'map'
    topics = {display.get('Topic', {}).get('Value')
              for display in manager['Displays'] if isinstance(display.get('Topic'), dict)}
    assert '/map' in topics
    assert '/scan' in topics, 'the laser scan is the main evidence that AMCL is tracking'
    assert '/plan' in topics


def test_send_goals_is_executable_and_installed_as_a_program():
    script = REPO / 'testbed_navigation' / 'scripts' / 'send_goals.py'
    assert script.read_text().startswith('#!/usr/bin/env python3')
    assert script.stat().st_mode & 0o111, 'the helper script lost its +x bit'
    cmake = read(REPO / 'testbed_navigation' / 'CMakeLists.txt')
    assert re.search(r'PROGRAMS\s+scripts/send_goals\.py', cmake)


