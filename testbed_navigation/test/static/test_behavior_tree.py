"""Behavior tree checks: valid XML, known node types, ids that exist upstream.

A tree is easy to write and hard to run: an unknown node type only fails when
bt_navigator tries to create it, and a planner_id typo only fails when a goal
arrives. Both are checked here against the parameter file that will actually be
loaded, without starting a single node.
"""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[3]
NAV = REPO / 'testbed_navigation'
TREE = NAV / 'behavior_trees' / 'navigate_to_pose_testbed.xml'
PARAMS = yaml.safe_load((NAV / 'config' / 'nav2_params.yaml').read_text())


def test_behavior_tree_is_valid_xml_with_known_node_types():
    tree = ET.parse(TREE).getroot()
    assert tree.tag == 'root'
    assert tree.get('main_tree_to_execute') == 'MainTree'
    ids = {node.get('ID') for node in tree.iter('BehaviorTree')}
    assert 'MainTree' in ids

    # Custom nodes the tree uses must be enabled in bt_navigator.plugin_lib_names.
    enabled = ' '.join(PARAMS['bt_navigator']['ros__parameters']['plugin_lib_names'])
    tree_text = TREE.read_text()
    expected = {
        'ComputePathToPose': 'nav2_compute_path_to_pose_action_bt_node',
        'FollowPath': 'nav2_follow_path_action_bt_node',
        'ClearEntireCostmap': 'nav2_clear_costmap_service_bt_node',
        'Spin': 'nav2_spin_action_bt_node',
        'Wait': 'nav2_wait_action_bt_node',
        'BackUp': 'nav2_back_up_action_bt_node',
        'GoalUpdated': 'nav2_goal_updated_condition_bt_node',
    }
    for tag, library in expected.items():
        if f'<{tag}' in tree_text:
            assert library in enabled, f'{tag} needs {library}'


def test_bt_ids_match_the_loaded_plugins():
    """planner_id/controller_id in the tree must exist in the params file."""
    tree_text = TREE.read_text()
    planner_ids = set(PARAMS['planner_server']['ros__parameters']['planner_plugins'])
    controller_ids = set(PARAMS['controller_server']['ros__parameters']['controller_plugins'])

    for planner_id in re.findall(r'planner_id="([^"]+)"', tree_text):
        assert planner_id in planner_ids
    for controller_id in re.findall(r'controller_id="([^"]+)"', tree_text):
        assert controller_id in controller_ids
