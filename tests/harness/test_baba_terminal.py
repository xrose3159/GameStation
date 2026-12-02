import json

from integrations.native_baba.session import BabaSession


def line(**state):
    return 'GAMEBENCH_STATE ' + json.dumps(state) + '\n'


def session(tmp_path):
    game = BabaSession(tmp_path)
    game.private.mkdir()
    return game, game.private / 'game.log'


def test_native_win_is_not_overwritten_by_transition_in_same_read(tmp_path):
    game, log = session(tmp_path)
    win = dict(level='142level', won=True, moves=317, revision=424,
               native_puzzle_actions=327, objects=[{'name': 'baba', 'x': 1, 'y': 2}])
    log.write_text(line(level='142level', won=False, revision=423) + line(**win)
                   + line(level='', won=True, revision=425))
    assert game.state() == win
    with log.open('a') as stream:
        stream.write(line(level='another-level', won=False, revision=426))
    assert game.state() == win


def test_missing_native_task_win_cannot_be_reconstructed(tmp_path):
    game, log = session(tmp_path)
    log.write_text(line(level='142level', won=False, revision=1)
                   + line(level='', won=True, revision=2))
    assert game.state()['level'] == ''
    assert game.terminal_state is None


def test_partial_record_does_not_publish_or_freeze_a_win(tmp_path):
    game, log = session(tmp_path)
    win = line(level='142level', won=True, revision=2)
    log.write_text(line(level='142level', won=False, revision=1) + win[:20])
    assert game.state()['won'] is False
    assert game.terminal_state is None
    with log.open('a') as stream:
        stream.write(win[20:])
    assert game.state() == dict(level='142level', won=True, revision=2)
