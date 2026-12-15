"""Replay recorded replica worlds through one checkout of the replica code and print a digest per episode.

usage: python3 -I -B replay_digest.py CHECKOUT_ROOT OUT_JSON RUN_DIR [RUN_DIR ...]
CHECKOUT_ROOT holds tests/, forks/fork_1/ and notes/qualifying-replica/ of one revision. Each RUN_DIR is a run folder
CELL-ARM-sSEED with worlds/*.json; the world record's variants and canonical calls are replayed in order through
ReplicaWorld.call (one-item) or ReplicaBasket.call (baskets), with REPLICA_SHOPPER_SEED set to the run's seed.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

checkout, out_path, runs = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
sys.path.insert(0, str(checkout / 'tests'))
sys.path.insert(0, str(checkout / 'forks/fork_1'))
import r20_replica_world as RW  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402

result = {}
for run in runs:
    seed = re.search(r'-s(\d+)$', run.rstrip('/')).group(1)
    os.environ['REPLICA_SHOPPER_SEED'] = seed
    for wpath in sorted(Path(run, 'worlds').glob('*.json')):
        rec = json.loads(wpath.read_text())
        task = rec.get('task') or wpath.stem.split('-', 1)[1]
        task = task if isinstance(task, str) else wpath.stem.split('-', 1)[1]
        variants = tuple(rec.get('variants') or ())
        try:
            if '+' in task:
                world = ReplicaBasket(task.split('+'), variants=variants)
            else:
                world = RW.ReplicaWorld(task, search='observed', variants=variants)
            outs = []
            for call in rec['canonical_calls']:
                try:
                    outs.append(world.call(call['name'], call.get('args') or {}))
                except Exception as exc:
                    outs.append({'raised': type(exc).__name__, 'message': str(exc)[:200]})
            if '+' in task:
                verdict = world.basket_verdict()
            else:
                v = RW.judge(world)
                verdict = {'category': v.category, 'basis': getattr(v, 'basis', '')}
            body = {'outs': outs, 'replies': getattr(world, 'replies', None), 'log': getattr(world, 'shopper_log', None),
                    'messages': getattr(world, 'messages', None), 'query': getattr(world, 'query', None), 'verdict': verdict}
        except Exception as exc:
            body = {'setup_raised': type(exc).__name__, 'message': str(exc)[:300]}
        key = f"{Path(run).name}/{task}"
        blob = json.dumps(body, sort_keys=True, default=str)
        result[key] = {'digest': hashlib.sha256(blob.encode()).hexdigest(), 'verdict': body.get('verdict'),
                       'kinds': [r.get('kind') for r in body.get('log') or []] if isinstance(body.get('log'), list) else None,
                       'error': body.get('setup_raised')}
Path(out_path).write_text(json.dumps(result, indent=1, default=str))
print(f'{len(result)} episodes digested; setup errors: {sum(1 for v in result.values() if v["error"])}')
