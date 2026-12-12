import json, sys
from pathlib import Path
p = Path(sys.argv[1])
bad = 0
cnt = {}
for f in sorted((p/'tasks').glob('*.json')):
    t = json.load(open(f))
    b = t['params']['bezifa']
    npts = sum(1 for i in b['ligubo'] if i >= 0)
    ls = len(b['sase'])
    cnt[(npts, ls)] = cnt.get((npts, ls), 0) + 1
    if ls != 2 + npts:
        bad += 1
    # quick shape check of request: count 'Also' / 'and a' is not reliable; skip
print('(points, len(sase)) -> tasks:', cnt, 'mismatch:', bad)
