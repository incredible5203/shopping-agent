"""Paid judgement on the R20 qualifying replica through fork_eval.py.

fork_eval.py points an agent's import-time proxy clients (``_llm``, ``_env``, ``_llm_short``) at each episode's
RealProxy, which Sasu-line sources need. Here it runs inside the replica patch (``r20_replica_world.patched_r16``), so
``r16_live_worlds.LiveWorld(task)`` builds the replica world and ``judge`` is the replica's judge. Arguments are
fork_eval.py's (without --basket and --world, which belong to the local worlds).

``--store-variants a,b`` passes replica store variants to every world (for example ``subject_shopper``, the agent_v9
plan's I1).

Usage: python3 -I forks/fork_2/replica_eval.py --out DIR --slots X0 X1 --build COMMIT --path X0=... --artifact X0=...
       [--store-variants subject_shopper]
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

RUNNER = ROOT / 'forks' / 'fork_1' / 'fork_eval.py'
sys.path.insert(0, str(RUNNER.parent))
import worlds  # noqa: E402,F401  (defined against the unpatched LiveWorld before the patch)
import basket_world  # noqa: E402,F401
args, variants = sys.argv[1:], ()
if '--store-variants' in args:
    at = args.index('--store-variants')
    variants = tuple(v for v in args[at + 1].split(',') if v and v != 'none')
    args = args[:at] + args[at + 2:]
sys.argv = [str(RUNNER)] + args
with RW.patched_r16(search='observed', variants=variants):
    runpy.run_path(str(RUNNER), run_name='__main__')
