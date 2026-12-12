import gzip, json, re, sys
from collections import Counter
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-a2-residue')
import race_questions as rq
c = Counter()
for race, rdir in rq.RACES.items():
    for eid, _, _ in rq.episodes(rq.H / rdir, rq.AGENTS['sasu_v8']):
        b = json.load(gzip.open(rq.H / rdir / 'raw' / 'feedback' / eid[:2] / f'{eid}.json.gz'))['body']
        for st in b.get('interaction') or []:
            msg = st.get('message')
            if msg and rq.count_props(msg)[0] is None:
                c[(race, msg[:110])] += 1
for k, v in sorted(c.items()):
    print(v, k)
