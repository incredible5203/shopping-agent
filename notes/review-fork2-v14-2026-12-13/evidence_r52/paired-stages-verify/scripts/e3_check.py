"""Verifier's E3-2/E3-3/E3-4/E3-5 with own classifier (race 52). Shape = most common line count of passing orders
(fallback placed orders). E3-3 per field_divergence: failed run, passable task, a 'usual' held-back property
(heard by >half of passing runs of the task) lacking and never asked."""
import pickle, collections, sys, math, random
sys.dont_write_bytecode = True
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
by_task = collections.defaultdict(list)
for m in M: by_task[m['task']].append(m)
def heard(m): return {x['prop'] for x in m['msgs'] if x['cls'] == 'requirement'}
held = {}
for t, g in by_task.items():
    c = collections.Counter(p for m in g for p in heard(m))
    held[t] = {p for p, n in c.items() if n >= 2}
shape = {}
for t, g in by_task.items():
    s = collections.Counter(len(m['cart']) for m in g if m['term'] == 'placed_order' and m['passed'] and m['cart'])
    if not s: s = collections.Counter(len(m['cart']) for m in g if m['term'] == 'placed_order' and m['cart'])
    shape[t] = 'several' if s and s.most_common(1)[0][0] > 1 else 'one'
def asked_has(m, p): return any(p == q or p in q for x in m['msgs'] for q in (x['asked'] or []))
def e3(val=None):
    sel = lambda a: [m for m in M if m['agent'] == a and (val is None or m['validator'] == val)]
    print(f'== validator {val or "all"}')
    for a in ('train', 'sasu_v8'):
        q = collections.Counter()
        for m in sel(a):
            for x in m['msgs']:
                if x['asked']:
                    q[(shape[m['task']], 'n')] += 1; q[(shape[m['task']], 'single')] += len(x['asked']) == 1
        print(f'  E3-2 {a:8s} several: single {q[("several","single")]}/{q[("several","n")]} = {100*q[("several","single")]/q[("several","n")]:.1f}%  one: {q[("one","single")]}/{q[("one","n")]}')
    e33 = {}
    for a in ('train', 'sasu_v8'):
        n = 0; byw = collections.Counter()
        for m in sel(a):
            if m['passed']: continue
            passers = [x for x in by_task[m['task']] if x['passed'] and x is not m]
            if not passers: continue
            usual = {p for p in held[m['task']] if sum(p in heard(x) for x in passers) * 2 > len(passers)}
            lack = usual - heard(m)
            if lack and any(not asked_has(m, p) for p in lack):
                # field_divergence takes the worst 'how' over lacking props: never if any lacking prop never asked
                n += 1; byw[m['family']] += 1
        e33[a] = n
        print(f'  E3-3 {a:8s} failed runs, first stage dialogue/never-asked: {n}  by world {dict(sorted(byw.items()))}')
    print(f'  E3-3 diff {e33["train"] - e33["sasu_v8"]:+d} (threshold <= +3)')
    for sh, lab in (('one', 'E3-4'), ('several', 'E3-5')):
        per = {}
        for a in ('train', 'sasu_v8'):
            for m in sel(a):
                t = m['task']
                if shape[t] != sh or not held[t]: continue
                per.setdefault(t, {}).setdefault(a, []).append(len(heard(m) & held[t]) / len(held[t]))
        tasks = [t for t in per if 'train' in per[t] and 'sasu_v8' in per[t]]
        d = [sum(per[t]['train'])/len(per[t]['train']) - sum(per[t]['sasu_v8'])/len(per[t]['sasu_v8']) for t in tasks]
        tr = sum(sum(per[t]['train'])/len(per[t]['train']) for t in tasks)/len(tasks); sa = sum(sum(per[t]['sasu_v8'])/len(per[t]['sasu_v8']) for t in tasks)/len(tasks)
        random.seed(1); bs = sorted(sum(random.choice(d) for _ in d)/len(d) for _ in range(4000))
        print(f'  {lab} {sh}: tasks {len(tasks)} train {100*tr:.1f}% sasu {100*sa:.1f}% diff {100*(tr-sa):+.1f} pts  boot95 [{100*bs[100]:+.1f},{100*bs[3899]:+.1f}] higher {sum(x>0 for x in d)} lower {sum(x<0 for x in d)}')
e3('5FRa6j'); e3()
