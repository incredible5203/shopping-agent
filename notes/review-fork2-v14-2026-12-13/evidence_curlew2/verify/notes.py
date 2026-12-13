"""World notes per run (event_probe.notes_of logic re-implemented) and price-note counts by race and agent.
A run counts as a price-note run when ANY note of it matches event_probe's price pattern (not the alphabetical first kind).
Usage: python3 -I -B notes.py PKL [PKL ...]"""
import pickle, re, sys, json, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as E

def run_notes(r):
    out = []
    for s in (r['body'] or {}).get('interaction') or []:
        for c in s.get('calls') or []:
            n = E.notes_of(c.get('observation'))
            if n:
                out.append((s['step_index'], c.get('tool_name'), n))
    return out

for path in sys.argv[1:]:
    runs = pickle.load(open(path, 'rb'))
    print('==', path)
    for a in ('Curlew2', 'sasu_v8', 'train'):
        rs = [r for r in runs if r['agent'] == a]
        first_kind = collections.Counter()
        first_kind_alpha = collections.Counter()
        anyprice = []
        firstprice = []
        for r in rs:
            ns = run_notes(r)
            if not ns:
                continue
            k = E.kind_of(ns[0][2])
            first_kind_alpha[k.split('+')[0]] += 1
            first_kind[k] += 1
            if any('price' in E.kind_of(n) for _, _, n in ns):
                anyprice.append(r)
            if 'price' in k:
                firstprice.append(r)
        print(f"  {a}: runs with any note {sum(first_kind.values())}; first-note kinds {dict(first_kind)}")
        print(f"     alpha-first (as note_kind.py) {dict(first_kind_alpha)}")
        print(f"     first note contains a price note: {len(firstprice)} runs, passed {sum(r['passed'] for r in firstprice)}; any price note: {len(anyprice)} runs, passed {sum(r['passed'] for r in anyprice)}")
