import json, sys
from pathlib import Path
p = Path(sys.argv[1])
for tid in sys.argv[2:]:
    t = json.load(open(p/'tasks'/f'{tid}.json'))
    b = t['params']['bezifa']
    pts = [n for n, i in zip(b['duno'], b['ligubo']) if i >= 0]
    dec = [n for n, i in zip(b['duno'], b['ligubo']) if i < 0]
    print('==', tid, 'points', pts, 'decoys', dec)
    print(t['request_text'])
    print()
