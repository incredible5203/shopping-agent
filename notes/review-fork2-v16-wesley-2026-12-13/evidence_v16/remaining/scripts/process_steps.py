import json, os, glob, collections, sys
sys.dont_write_bytecode = True
base = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
rows = collections.Counter()
detail = []
for run in sorted(os.listdir(base)):
    ev = os.path.join(base, run, 'events')
    if not os.path.isdir(ev):
        continue
    for f in sorted(os.listdir(ev)):
        try:
            d = json.load(open(os.path.join(ev, f)))
        except Exception as e:
            continue
        if not isinstance(d, list):
            continue
        for e in d:
            if isinstance(e, dict) and e.get('kind') == 'brief':
                b = e.get('brief') or {}
                for p in b.get('process') or []:
                    if not isinstance(p, dict): continue
                    when = p.get('when'); m = p.get('messages')
                    rows[(when, bool(m))] += 1
                    detail.append((run, f, when, m, str(p.get('step'))[:90]))
                break
print('counts (when, has messages):', dict(rows))
for r in detail:
    if r[2] != 'choose':
        print('NONCHOOSE', r)
tasks = collections.defaultdict(set)
for r in detail:
    tasks[(r[2], bool(r[3]))].add(r[1].split('-',1)[1] if '-' in r[1] else r[1])
for k,v in tasks.items(): print(k, len(v), sorted(v)[:20])
