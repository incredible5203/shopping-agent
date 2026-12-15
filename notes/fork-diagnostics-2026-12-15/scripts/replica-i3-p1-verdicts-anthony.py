"""Replay saved basket worlds through one checkout and print, per world, the verdict parts (category, points, asked,
led, heard) and the shopper-log kinds. usage: python3 -I -B p1_verdicts.py CHECKOUT OUT_JSON WORLD_GLOB"""
import glob, json, os, re, sys
from pathlib import Path
checkout, out = Path(sys.argv[1]), sys.argv[2]
sys.path.insert(0, str(checkout / 'tests')); sys.path.insert(0, str(checkout / 'forks/fork_1'))
import r20_replica_world as RW  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402
res = {}
for path in sorted(glob.glob(sys.argv[3])):
    run = Path(path).parent.parent.name
    os.environ['REPLICA_SHOPPER_SEED'] = re.search(r'-s(\d+)$', run).group(1)
    rec = json.load(open(path)); task = Path(path).stem.split('-', 1)[1]
    world = ReplicaBasket(task.split('+'), variants=tuple(rec.get('variants') or ()))
    for call in rec['canonical_calls']:
        world.call(call['name'], call.get('args') or {})
    v = world.basket_verdict()
    res[f'{run}/{task}'] = {'parts': [{k: p.get(k) for k in ('task', 'category', 'points', 'asked', 'led', 'heard')} for p in v.get('parts') or []],
                            'kinds': [r['kind'] for r in world.shopper_log], 'replies': world.replies, 'complete': v.get('complete')}
Path(out).write_text(json.dumps(res, indent=1))
print(len(res), 'worlds')
