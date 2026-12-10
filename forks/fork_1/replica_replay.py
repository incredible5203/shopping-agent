"""Offline replay of a paid R20 replica run (``forks/fork_2/replica_eval.py`` output) against another agent version.

Runs ``replay.py`` inside the replica patch (``r20_replica_world.patched_r16``), so each episode's recorded model
output is served back in call order against a fresh replica world of the same task. No network, no key, no cost.
The run is exact while the agent sends the requests the recorded agent sent; the first request that differs is the
divergence point, after which later responses only approximate what a model would have said. Replaying the recorded
version itself checks that the replay is exact; replaying another version shows where, and whether, it would differ.

Usage: python3 -I forks/fork_1/replica_replay.py --calls RUN/calls.jsonl --agent PATH [--tasks t-...] [--brief]
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

RUNNER = Path(__file__).resolve().parent / 'replay.py'
sys.path.insert(0, str(RUNNER.parent))
import worlds  # noqa: E402,F401  (defined against the unpatched LiveWorld before the patch)
import basket_world  # noqa: E402,F401
sys.argv = [str(RUNNER)] + sys.argv[1:]
with RW.patched_r16(search='observed'):
    runpy.run_path(str(RUNNER), run_name='__main__')
