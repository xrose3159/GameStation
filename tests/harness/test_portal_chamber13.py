import copy
import json
import struct
from pathlib import Path

import pytest

from integrations.portal_scoring_v4 import candidate
from integrations.fine_scoring import EvidenceError
from integrations.scoring_dispatch import FINE, V4, fingerprint, evaluate
from integrations.native_portal.task import configuration, CANDIDATE_TASK
from integrations.native_portal.chamber13_fixture import instrument


def receipt(ids=(), attempts=None, won=False):
    c = configuration(CANDIDATE_TASK)
    return dict(fixture_id=c['task_id'], map=c['map'], judge_version='portal-native-v1',
                progress_collector=c['collector'], diagnostic=False, ticks_elapsed=600,
                elapsed_game_seconds=10, deaths=0, exit_reached=won,
                exit_event=c['exit']['receipt'] if won else None,
                progress_attempts=attempts or [dict(id=0, snapshots=[dict(revision=600, milestones=list(ids))])])


def test_idle_partial_complete_and_versioned_dispatch():
    assert candidate(receipt())[1]['score'] == 0
    assert candidate(receipt(['cube_first']))[1]['score'] == 3
    assert candidate(receipt(['cube_first', 'entry_switch']))[1]['score'] == 10
    assert candidate(receipt(won=True))[1]['score'] == pytest.approx(99.833333)
    task = dict(game='portal', id=CANDIDATE_TASK)
    assert evaluate(V4, task, receipt(), fingerprint(V4))[0]['score'] == 0
    # Historical receipts must not be relabeled with the current executable rules.
    from integrations.suite_scoring import ScoreError
    old = '0d4fae999c47783a84c1576e8a5b4d9a33f206d3f8618ab7f25dbb406b8760dc'
    with pytest.raises(ScoreError, match='fingerprint'):
        evaluate(FINE, task, receipt(), old)


def test_active_selection_and_other_game_arithmetic_survive_migration():
    from integrations.suite import catalog, task_for, task_start_options, fixture_check
    from test_scoring_protocol import rally
    task = task_for('portal')
    assert catalog()['scoring_protocol'] == V4
    assert task['id'] == CANDIDATE_TASK and fixture_check(task)['ready']
    assert task_start_options(task)['portal_task_id'] == CANDIDATE_TASK
    assert evaluate(V4, task, receipt(['cube_first']), fingerprint(V4))[0]['score'] == 3
    rally_task = task_for('art_of_rally')
    before = evaluate(FINE, rally_task, rally(), fingerprint(FINE))[0]
    after = evaluate(V4, rally_task, rally(), fingerprint(V4))[0]
    assert after == dict(before, protocol=V4)


def test_retry_does_not_merge_disjoint_achievements():
    r = receipt(attempts=[dict(id=0, snapshots=[dict(revision=300, milestones=['cube_first'])]),
                          dict(id=1, snapshots=[dict(revision=600, milestones=['energy_catcher'])])])
    r['deaths'] = 1
    assert candidate(r)[1]['score'] == 15
    r['progress_attempts'][1]['snapshots'].append(dict(revision=601, milestones=['energy_catcher']))
    with pytest.raises(EvidenceError):
        candidate(r)


@pytest.mark.parametrize('change', [dict(diagnostic=True), dict(ticks_elapsed=1),
    dict(exit_reached=True), dict(map='testchmb_a_14_advanced'), dict(progress_collector=None),
    dict(elapsed_game_seconds=float('nan'))])
def test_invalid_evidence_never_becomes_zero(change):
    with pytest.raises(EvidenceError):
        candidate(dict(receipt(), **change))


def test_duplicate_milestone_rejected():
    with pytest.raises(EvidenceError):
        candidate(receipt(['cube_first', 'cube_first']))


def test_observers_preserve_original_outputs_and_require_activator_filters(tmp_path):
    c = configuration(CANDIDATE_TASK)
    definitions = c['milestones'] + [dict(c['exit'], id='native_exit')]
    blocks = []
    for m in definitions:
        pairs = dict(m['contract'], hammerid=m['hammerid'])
        pairs[m['event']] = m.get('guard_output', 'original,OriginalAction,,0,-1')
        blocks.append('{\n' + '\n'.join(f'"{k}" "{v}"' for k,v in pairs.items()) + '\n}')
    blocks += ['{"targetname" "filter_weight_box"\n"filtername" "box"}',
               '{"targetname" "filter_combine_ballpermit_alt"\n"balltype" "3"}']
    entities = ('\n'.join(blocks)+'\0').encode()
    header = bytearray(1036);header[:4] = b'VBSP'
    struct.pack_into('<ii', header, 8, len(header), len(entities))
    original = bytes(header)+entities+b'UNCHANGED_GEOMETRY'
    src=tmp_path/'src.bsp';src.write_bytes(original);out=tmp_path/'out.bsp'
    result=instrument(src,out,c)
    data=out.read_bytes();offset,length=struct.unpack_from('<ii',data,8)
    assert data[16:len(original)] == original[16:]
    assert src.read_bytes() == original
    assert data[offset:offset+length].count(b'GAMEBENCH_PROGRESS_') == 9
    assert len(result['native_trigger_contracts']) == 10
    src.write_bytes(original.replace(b'"filtername" "box"', b'"filtername" "bad"'))
    with pytest.raises(ValueError,match='activator filter'):
        instrument(src,out,c)
