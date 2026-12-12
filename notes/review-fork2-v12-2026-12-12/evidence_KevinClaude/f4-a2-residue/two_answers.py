"""Proxy for v12's wide-mode trigger in races: sasu_v8 stacked questions whose reply names 2+ of the asked properties."""
import gzip, json, sys
from collections import Counter
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-a2-residue')
import race_questions as rq
from pacing_replies import labels_of
c = Counter(); ex = []
for race, rdir in rq.RACES.items():
    for eid, _, _ in rq.episodes(rq.H / rdir, rq.AGENTS['sasu_v8']):
        b = json.load(gzip.open(rq.H / rdir / 'raw' / 'feedback' / eid[:2] / f'{eid}.json.gz'))['body']
        msgs = [(st.get('message'), st.get('shopper_message')) for st in b.get('interaction') or [] if st.get('message')]
        for i, (msg, rep) in enumerate(msgs):
            item, labels = labels_of(msg)
            if len(labels) < 2:
                continue
            low = str(rep or '').lower()
            named = [l for l in labels if l.lower() in low]
            c[(race, f'stacked{len(labels)}', f'names {min(len(named), 2)}+' if len(named) >= 2 else f'names {len(named)}')] += 1
            if len(named) >= 2:
                later = [labels_of(m)[1] for m, _ in msgs[i + 1:]]
                ex.append((race, b.get('task_id'), labels, str(rep)[:200], 'later q widths', [len(x) for x in later]))
for k in sorted(c): print(k, c[k])
print(len(ex))
for e in ex[:25]: print(e)
