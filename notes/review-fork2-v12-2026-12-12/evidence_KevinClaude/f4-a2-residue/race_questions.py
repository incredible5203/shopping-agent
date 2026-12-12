"""Count sasu_v8's (and train's) customer messages in races 49-51 by the number of properties a question names.

Reads the public race harvests (read-only). Question templates (read from control/agent_v8.py as text):
 - stacked:  "What a, b or c would you like for the ITEM?"            (7426)
 - single:   "What a would you like for the ITEM" [", for example x or y"] "?"   (7670-7671)
Writes nothing to the repository.
"""
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

H = Path('/work/_tensor/oro/harvest')
RACES = {'49': 'race49-2026-12-10', '50': 'race50-2026-12-11', '51': 'race51-2026-12-12'}
AGENTS = {'sasu_v8': '06b18422-cab0-7988-8000-c61201e76116',
          'train_v1': '06b1a93e-1129-7e5d-8000-8f587de472cd',
          'train_v2': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
Q = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example (.+?))?\?$', re.S)


def episodes(race_dir, agent):
    out = []
    for p in (race_dir / 'raw' / 'race').glob(f'*/{agent}/problems.json.gz'):
        body = json.load(gzip.open(p))['body']
        for g in body.get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                out.append((it.get('episode_result_id'), it.get('item_id'), (g.get('identity') or {}).get('validator_hotkey')))
        for pr in body.get('problems') or []:
            for v in pr.get('validator_results') or []:
                eid = v.get('episode_result_id') if isinstance(v, dict) else None
                if eid:
                    out.append((eid, pr.get('problem_id'), v.get('validator_hotkey')))
    seen, uniq = set(), []
    for e in out:
        if e[0] and e[0] not in seen:
            seen.add(e[0])
            uniq.append(e)
    return uniq


def count_props(text):
    hit = Q.match(text.strip())
    if not hit:
        return None, None
    body = hit.group(1)
    if ' or ' in body:
        head, last = body.rsplit(' or ', 1)
        return len([x for x in head.split(', ') if x.strip()]) + 1, hit.group(2)
    return 1, hit.group(2)


def main():
    totals = {}
    for race, rdir in RACES.items():
        for name, agent in AGENTS.items():
            eps = episodes(H / rdir, agent)
            if not eps:
                continue
            c = Counter()
            missing = 0
            per_run_max = Counter()
            for eid, _, _ in eps:
                f = H / rdir / 'raw' / 'feedback' / eid[:2] / f'{eid}.json.gz'
                if not f.exists():
                    missing += 1
                    continue
                b = json.load(gzip.open(f))['body']
                mx = 0
                for st in b.get('interaction') or []:
                    msg = st.get('message')
                    if not msg:
                        continue
                    n, _ = count_props(msg)
                    c['messages'] += 1
                    if n is None:
                        c['other (not a property question)'] += 1
                    else:
                        c[f'{n} prop'] += 1
                        mx = max(mx, n)
                per_run_max[mx] += 1
            totals[(race, name)] = c
            print(race, name, 'episodes', len(eps), 'missing feedback', missing, dict(sorted(c.items())), 'run max', dict(sorted(per_run_max.items())))
    print()
    for name in AGENTS:
        agg = Counter()
        for (race, n), c in totals.items():
            if n == name:
                agg.update(c)
        q = sum(v for k, v in agg.items() if k.endswith(' prop'))
        print(name, 'races 49-51:', dict(sorted(agg.items())), '| property questions', q, '| 4+ props', sum(v for k, v in agg.items() if k.endswith(' prop') and int(k.split()[0]) >= 4))


if __name__ == '__main__':
    main()
