"""Supply empty recovery state only for disconnected snapshots from frozen B."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'v8-build'))
import regression_trace as reader

original = reader.snapshot


def snapshot(cls, frozen, tracing, events):
    assert not {'incidents', 'depleted', 'examined'}.intersection(frozen)
    state = dict(frozen, incidents=[], depleted=set(), examined=set())
    return original(cls, state, tracing, events)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    reader.snapshot = snapshot
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        reader.main(Path(sys.argv[1]).resolve(), sys.argv[2])
