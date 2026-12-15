"""Offline feasibility: would demoting plan labels that do not split the candidates raise the held-back property?
For one-item replica episodes whose task holds a need back. Reads call logs and world records only."""
import collections, glob, gzip, json, os, re, sys
ROOT = '/work/_tensor/oro'
TASKS = json.load(gzip.open(ROOT + '/private/oro/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())
ARMS = {'XING': ROOT + '/local-runs/wesley-2026-12-14/m0', 'v0': ROOT + '/local-runs/kevin-2026-12-14/f3v0',
        'v1': ROOT + '/local-runs/kevin-2026-12-14/f3v1', 'v2': ROOT + '/local-runs/kevin-2026-12-14/f3v2',
        'v3': ROOT + '/local-runs/kevin-2026-12-15/f3v3'}

def text_of(m):
    c = m.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')

def picks(content):
    s = content.strip(); a, b = s.find('{'), s.rfind('}')
    for cand in (s, s[a:b + 1] if 0 <= a < b else ''):
        try:
            g = json.loads(cand) if cand else None
        except ValueError:
            g = None
        if isinstance(g, dict) and isinstance(g.get('ask'), list):
            return [p for p in g['ask'] if isinstance(p, dict)]
    return None

def label_match(label, key):
    l, k = norm(label), norm(key)
    return bool(l) and (l == k or l in k.split(' and ') or (len(l) >= 4 and (l in k or k in l)))

rows = collections.Counter(); detail = []
for arm, root in ARMS.items():
    for run in sorted(glob.glob(os.path.join(root, '[ABCD]-*-s0/'))):
        plans = {}
        for line in open(run + 'calls.jsonl'):
            r = json.loads(line)
            resp = r.get('response') if isinstance(r.get('response'), dict) else {}
            got = picks(text_of(((resp.get('choices') or [{}])[0] or {}).get('message') or {}))
            if got is not None and r['episode'] not in plans:
                plans[r['episode']] = got
        for line in open(run + 'episodes.jsonl'):
            e = json.loads(line); spec = TASKS[e['task']]
            if not spec['hidden_needs']:
                continue
            held = [norm(h['field']) for h in spec['hidden_needs']]
            plan = [p for p in (plans.get(e['episode']) or []) if (p.get('item') in (1, None))]
            labels = [str(p.get('label') or '') for p in plan]
            world = json.load(open(glob.glob(os.path.join(run, 'worlds', f"*-{e['task']}.json"))[0]))
            seen = {}
            for call, obs in zip(world['canonical_calls'], world['canonical_observations']):
                if call['name'] == 'contact_customer':
                    break
                if not isinstance(obs, dict):
                    continue
                recs = obs.get('listings_set') if isinstance(obs.get('listings_set'), list) else ([obs] if obs.get('facts') else [])
                for x in recs:
                    if isinstance(x, dict) and x.get('id'):
                        seen[x['id']] = x
            aisles = collections.Counter(x.get('aisle_name') for x in seen.values())
            top = aisles.most_common(1)[0][0] if aisles else None
            budget = (spec['labels'].get('rules') or {}).get('budget')
            cands = [x for x in seen.values() if x.get('aisle_name') == top and x.get('stock_ok', True)
                     and (not isinstance(budget, (int, float)) or (x.get('price') or 0) <= budget)]
            def split(label):
                vals = set()
                for x in cands:
                    for k, v in (x.get('facts') or {}).items():
                        if label_match(label, k):
                            vals.add(norm(v))
                return len(vals)
            spread = [split(l) for l in labels]
            order = [l for l, s in zip(labels, spread) if s >= 2] + [l for l, s in zip(labels, spread) if s < 2]
            def rank(seq):
                hits = [i + 1 for i, l in enumerate(seq) if any(label_match(l, h) or label_match(h, l) for h in held)]
                return hits[0] if hits else None
            r0, r1 = rank(labels), rank(order)
            hs = [s for l, s in zip(labels, spread) if any(label_match(l, h) or label_match(h, l) for h in held)]
            cls = lambda r: 'absent' if r is None else ('1-3' if r <= 3 else '4+')
            rows[(cls(r0), cls(r1))] += 1
            detail.append((arm, os.path.basename(run.rstrip('/'))[:1], e['task'], len(cands), r0, r1, hs[:1], len(labels),
                           sum(s >= 2 for s in spread), bool((e.get('verdict') or {}).get('correct'))))
print('episodes', len(detail))
print('held-back rank class, plan order -> decisive-first order:', dict(rows))
by_task = collections.defaultdict(list)
for d in detail:
    by_task[d[2]].append(d)
for t, ds in sorted(by_task.items()):
    print(t, TASKS[t]['hidden_needs'][0]['field'], '| ranks plan->new:', [(d[4], d[5]) for d in ds][:20], '| held spread', [d[6] for d in ds][:6], '| candidates', [d[3] for d in ds][:6])
