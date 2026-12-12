import sys, json, gzip, random, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
race = int(sys.argv[1]); n = int(sys.argv[2])
random.seed(7)
paths = feedback_paths(race)
random.shuffle(paths)
shown = 0
stepkeys = collections.Counter()
for p in paths[:400]:
    b = json.load(gzip.open(p))['body']
    for st in b.get('interaction') or []:
        stepkeys.update(st.keys())
        if st.get('shopper_message') and shown < n:
            args = [c.get('args') for c in st.get('calls') or []]
            print('---', b['task_id'], b['family'])
            print('  Q:', json.dumps(args)[:300])
            print('  A:', str(st['shopper_message'])[:300])
            shown += 1
print(stepkeys)
