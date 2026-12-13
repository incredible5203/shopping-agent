"""Per-task outcome history over all local recordings, with version identified by artifact hash."""
import json, glob, os, hashlib, re, sys, collections
F2 = '/work/_tensor/oro/private/oro/forks/fork_2'
EV = F2 + '/eval'
ver_of = {}
for p in glob.glob(F2 + '/agent_v*.py'):
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
    ver_of[h] = os.path.basename(p)[6:-3]
src = F2 + '/control/agent_v8.py'
if os.path.exists(src):
    ver_of[hashlib.sha256(open(src, 'rb').read()).hexdigest()[:8]] = 'sasu_v8'
D1 = {}
for p in glob.glob(F2 + '/agent_v*.py'):
    D1[os.path.basename(p)[6:-3]] = 'def pick_swap' in open(p).read()
want = sys.argv[1:]
rows = []
for run in sorted(os.listdir(EV)):
    arts = glob.glob(os.path.join(EV, run, 'artifacts', '*.py'))
    slotver = {}
    for a in arts:
        slot, h = os.path.basename(a)[:-3].split('-', 1)
        slotver[slot] = ver_of.get(h[:8], 'unknown:' + h[:8])
    ep = os.path.join(EV, run, 'episodes.jsonl')
    if not os.path.exists(ep): continue
    for l in open(ep):
        d = json.loads(l)
        tasks = d['task'].split('+')
        for t in tasks:
            if t not in want: continue
            v = d.get('verdict') or {}
            cat = v.get('category')
            if len(tasks) > 1:
                for x in v.get('details') or []:
                    if isinstance(x, dict):
                        for pp in x.get('parts') or []:
                            if pp['task'] == t: cat = pp['category']
            # pick_swap / silent swap events
            evf = os.path.join(EV, run, 'events', d['episode'].replace(':', '-') + '.json')
            kinds = collections.Counter()
            if os.path.exists(evf):
                for x in json.load(open(evf)):
                    if x.get('kind') in ('pick_swap', 'silent_search', 'swap_refused'):
                        kinds[x['kind'] + ('+' if x.get('moved') else '')] += 1
            fin = [l['id'] for l in (d.get('orders') or [{}])[-1].get('lines', [])] if d.get('orders') else []
            ver = slotver.get(d['slot'], '?')
            rows.append((run, d['slot'], ver, D1.get(ver), 'single' if len(tasks) == 1 else 'basket', t, cat, fin, dict(kinds)))
for r in rows: print(*r)
print()
for t in want:
    for mode in ('single', 'basket'):
        g = [r for r in rows if r[5] == t and r[4] == mode]
        for d1 in (True, False, None):
            h = [r for r in g if r[3] is d1]
            if h:
                print(t, mode, 'D1' if d1 else ('noD1' if d1 is False else 'unknown-ver'), f'correct {sum(r[6]=="correct" for r in h)}/{len(h)}', collections.Counter(r[6] for r in h), sorted(collections.Counter(r[2] for r in h).items()))
