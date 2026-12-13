# silent_search / swap_refused events across forks/fork_2/eval/run*/events, with the fate of moved swaps.
import sys
sys.dont_write_bytecode = True
import glob, json, os, collections
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
c = collections.Counter(); moved = []; aura = []
for d in sorted(glob.glob(E + '/run*')):
    if not os.path.exists(d + '/episodes.jsonl'): continue
    res = {(r.get('slot'), r['task']): r for r in map(json.loads, open(d + '/episodes.jsonl'))}
    if os.path.exists(d + '/calls.jsonl') and 'Aura swapped the line: p-' in open(d + '/calls.jsonl').read(): aura.append(os.path.basename(d))
    for f in sorted(glob.glob(d + '/events/*.json')):
        slot, task = os.path.basename(f)[:-5].split('-', 1)
        ev = json.load(open(f))
        for e in ev if isinstance(ev, list) else []:
            if not isinstance(e, dict): continue
            k = e.get('kind')
            if k == 'swap_refused': c['swap_refused'] += 1
            if k != 'silent_search': continue
            c['silent_search'] += 1
            if e.get('moved'):
                r = res.get((slot, task)) or {}
                ordered = [x['id'] for o in r.get('orders') or [] for x in o.get('lines') or []]
                fate = 'reverted' if e['line'] in ordered and e['best'] not in ordered else 'kept' if e['best'] in ordered else 'neither'
                moved.append((os.path.basename(d), task[:40], e['line'], e['best'], fate))
            elif e.get('best'): c['named best, no move'] += 1
            else: c['no candidate, no move'] += 1
for m in moved: print(*m)
print(dict(c), '| moved', len(moved), collections.Counter(m[4] for m in moved), '| tasks', collections.Counter(m[1].split('+')[0] for m in moved))
print('run dirs with "Aura swapped the line: p-":', len(aura), '| distinct run numbers:', len({a.split('-')[0] for a in aura}))
