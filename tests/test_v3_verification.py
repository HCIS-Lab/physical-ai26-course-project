"""V3 separation, command-evidence and coverage-change regressions; no simulator."""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts/verification'))
from verify_v3 import (OBJECTS, separation_statistics, command_events, trajectory_evidence,
                       coverage_changes, strict_joint_order_count)


def row(positions):
    return {'object_position.'+o:p for o,p in zip(OBJECTS,positions)}


def test_pair_counts_are_not_episode_counts():
    data,_=separation_statistics([row([[0,0,0],[.05,0,0],[.025,.02,0]])])
    assert data['pair_observations_below_8cm']==3
    assert data['minimum_xy']['below_8cm']==1
    assert data['episodes_with_multiple_pairs_below_8cm']==1


def test_eight_centimetre_boundary_is_not_strictly_below():
    data,_=separation_statistics([row([[0,0,0],[.08,0,0],[1,0,0]])])
    assert data['minimum_xy']['below_8cm']==0


def test_float_tolerance_is_reported_separately():
    data,_=separation_statistics([row([[0,0,0],[.08-5e-7,0,0],[1,0,0]])])
    assert data['minimum_xy']['below_8cm']==1
    assert data['minimum_xy']['below_8cm_beyond_1um']==0


def test_xy_and_xyz_are_distinct_measurements():
    data,_=separation_statistics([row([[0,0,0],[.05,0,1],[2,0,0]])])
    assert data['minimum_xy']['below_8cm']==1
    assert data['minimum_xyz']['below_8cm']==0


def test_euclidean_distance_uses_both_horizontal_axes():
    data,_=separation_statistics([row([[0,0,0],[.06,.06,0],[2,0,0]])])
    assert data['minimum_xy']['below_8cm']==0


def test_command_switches_are_defined_by_sign():
    events=command_events([1,1,-1,-1,1,-1,1])
    assert events=={'closing':[2,5],'opening':[4,6],'initial_closed':False}


def test_initial_closed_state_is_not_a_new_closure():
    events=command_events([-1,-1,1])
    assert events['closing']==[] and events['initial_closed']


@pytest.mark.parametrize('values',[[],[np.nan],[np.inf],[[1,-1]]])
def test_invalid_command_vectors_rejected(values):
    with pytest.raises(ValueError):command_events(values)


def test_extra_commands_do_not_confirm_failed_grasps_or_recovery(tmp_path):
    (tmp_path/'v3_command_events.json').write_text(json.dumps([{'episode':0,'closing':[1,3,5,7],'opening':[2,4,6],'initial_closed':False}]))
    result=trajectory_evidence(tmp_path,tmp_path,'v3')
    assert result['episodes_with_more_than_three_closing_commands']==1
    assert result['confirmed_failed_grasps'] is None and result['confirmed_recoveries'] is None
    assert result['confirmed_perturbations'] is None


def test_new_empty_cells_and_lost_threshold_passes_are_separate():
    make=lambda matrix:{'extra':{'wide':{o:{'counts_x_y':matrix} for o in OBJECTS}}}
    changes=coverage_changes(make([[3,1],[0,2]]),make([[0,0],[2,3]]))
    for obj in OBJECTS:
        assert changes[obj]['new_empty_cells']==[[0,0],[0,1]]
        assert changes[obj]['previously_passing_now_deficient']==[[0,0]]
        assert changes[obj]['previously_deficient_now_passing']==[[1,1]]


def test_ties_are_not_counted_as_strict_combined_orderings():
    extra={'joint_xy_orderings':{'X: a; Y: b':2,'X: tie_within_1um; Y: b':1}}
    assert strict_joint_order_count(extra)==1
