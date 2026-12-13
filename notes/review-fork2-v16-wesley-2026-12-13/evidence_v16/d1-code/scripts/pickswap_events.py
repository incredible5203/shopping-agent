"""Count recorded pick_swap trace events in fork_2's local recordings (eval/run*/events/*.json), by moved flag,
and the 'Swap the line:' hint text in any recorded payload (calls.jsonl)."""
import glob, json, os, re, collections
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
tot = collections.Counter(); per = collections.defaultdict(collections.Counter); unmoved = []
for d in sorted(glob.glob(E + '/run*')):
    run = os.path.basename(d).split('-')[0]
    for f in glob.glob(d + '/events/*.json'):
        try: ev = json.load(open(f))
        except Exception: continue
        for e in ev if isinstance(ev, list) else []:
            if isinstance(e, dict) and e.get('kind') == 'pick_swap':
                k = 'moved' if e.get('moved') else 'not_moved'
                tot[k] += 1; per[run][k] += 1
                if not e.get('moved'): unmoved.append((run, os.path.basename(f), e.get('line'), e.get('best')))
print('pick_swap events, all runs:', dict(tot))
for r in sorted(per, key=lambda r: int(r[3:]) if r[3:].isdigit() else 0): print(' ', r, dict(per[r]))
print('not moved:', len(unmoved))
for u in unmoved: print('   ', u)
hint = collections.Counter(); swapped = collections.Counter()
for d in sorted(glob.glob(E + '/run*')):
    p = d + '/calls.jsonl'
    if not os.path.exists(p): continue
    t = open(p, errors='replace').read()
    run = os.path.basename(d).split('-')[0]
    hint[run] = len(re.findall(r'Swap the line: p-', t)); swapped[run] = len(re.findall(r'Aura swapped the line: p-', t))
print('calls.jsonl occurrences of "Swap the line: p-" (hint, no move):', {k: v for k, v in hint.items() if v})
print('calls.jsonl occurrences of "Aura swapped the line: p-":', {k: v for k, v in swapped.items() if v})
