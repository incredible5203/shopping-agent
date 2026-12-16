"""Measure disconnected B snapshots and verify unchanged declines with free-text edits."""
import hashlib
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / 'v8-build/regression_trace.py'
PIN = '75a2c1c8049333fab05e7479839b9d8338aebb3ea983fca43cd018c79961160f'


def same_decline(row):
    if row['native_requests'] != row['candidate_requests']:
        return False
    if row['correct'] != row['candidate_correct'] or row['native_end']['parts'] != row['candidate_end']['parts']:
        return False
    actions = []
    for label in ('native','candidate'):
        end, moves = row[label+'_end'], row[label+'_suffix']
        if end['orders'] or len(end['declines']) != 1 or len(moves) != 1:
            return False
        action, decline = moves[0], end['declines'][0]
        args = dict(action['args'])
        notes = [k for k in ('NoteNote','explanation_note') if k in args]
        if len(notes) != 1 or args.pop(notes[0]) != decline['note']:
            return False
        actions.append((action['name'],args,notes,decline['step']))
    return actions[0] == actions[1]


def main():
    raw = SCRIPT.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN
    before = "assert not row['stop'] and row['identical'] == (uid != SPECIAL), row"
    after = """assert not row['stop'], row
            if uid == SPECIAL or row['identical']:
                assert row['identical'] == (uid != SPECIAL), row
            else:
                assert same_decline(row), row
                print('Decline text only', uid)"""
    assert raw.decode().count(before)==1
    code = raw.decode().replace(before,after)
    scope = dict(__file__=str(SCRIPT), __name__='v10_history', same_decline=same_decline)
    exec(compile(code, str(SCRIPT), 'exec'),scope)
    original = scope['snapshot']

    def snapshot(cls, frozen, tracing, events):
        assert not {'incidents','depleted','examined','invoice'}.intersection(frozen)
        state = dict(frozen,incidents=[],depleted=set(),examined=set(),invoice={})
        return original(cls,state,tracing,events)

    scope.update(snapshot=snapshot, __file__=__file__)
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        scope['main'](Path(sys.argv[1]).resolve(),sys.argv[2])


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    main()
