"""Train runs whose dialogue G1 can change, and what sasu_v8's corresponding message yielded on the same task.

Classes (a run can be in several):
  A  choose gate: a message before the first cart write not in the interview form (G1 removes it);
  B  unused: fewer accepted messages than the world's budget;
  C  fewer property questions (frozen count) than every sasu_v8 run of the task;
  D  last slot taken by a post-cart message not in the interview form (order/process message).
Lost slot k: A -> index of the pre-cart message; D -> index of the post-cart message; B -> first unused index.
Sasu's yield at k: the held-back properties (corrected classifier) heard by sasu's messages at index >= k that the
train run did not hear ('tail yield'), and at exactly k ('slot yield'). Same-validator sasu run first.
Usage: python3 -I -B affected.py PKL TAG"""
import sys, pickle, collections, os, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann

runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
TAG = sys.argv[2]
rows = []


def heard_at(r, idx):
    m = r['m'][idx]
    return {m['subj_c']} & r['held_c'] if m['cls_c'] == 'req' and m['subj_c'] else set()


def short(m):
    q = 'Q' if ann.STRICT.match(m['text']) else ('q' if m['q_frozen'] else 'N')
    pos = 'pre' if m['pre'] else 'post'
    return f"{q}/{pos}:{m['text'][:70]!r}->{m['cls_c']}{'[' + m['subj_c'] + ']' if m['subj_c'] else ''}"


for t, g in sorted(by.items()):
    tr = [r for r in g if r['agent'] == 'train']
    sa = [r for r in g if r['agent'] == 'sasu_v8']
    if not tr or not sa:
        continue
    floor = min(r['nq_f'] for r in sa)
    for r in tr:
        cls = []
        ks = []
        if r['pre_np']:
            cls.append('A'); ks.append(r['pre_np'][0])
        if r['n'] < r['budget']:
            cls.append('B'); ks.append(r['n'])
        if r['nq_f'] < floor:
            cls.append('C')
        if r['post_np'] and r['post_np'][-1] == r['budget'] - 1:
            cls.append('D'); ks.append(r['post_np'][-1])
        if not cls:
            continue
        k = min(ks) if ks else None
        sas = sorted(sa, key=lambda x: x['validator'] != r['validator'])
        sy = []
        for s in sas:
            tail = set()
            slot = set()
            if k is not None:
                for i in range(k, s['n']):
                    tail |= heard_at(s, i)
                if k < s['n']:
                    slot = heard_at(s, k)
            sy.append({'val': s['validator'], 'passed': s['passed'], 'n': s['n'], 'nq': s['nq_f'],
                       'slot': sorted(slot - r['heard_c']), 'tail': sorted(tail - r['heard_c']),
                       'missing': sorted(s['held_c'] - s['heard_c']), 'msgs': [short(m) for m in s['m']]})
        twin = [x for x in tr if x is not r]
        rows.append({'race': TAG, 'world': r['world'], 'task': t, 'val': r['validator'], 'cls': ''.join(cls), 'k': k,
                     'passed': r['passed'], 'fc': r['fc'], 'n': r['n'], 'budget': r['budget'], 'nq': r['nq_f'],
                     'held': sorted(r['held_c']), 'missing': sorted(r['held_c'] - r['heard_c']),
                     'msgs': [short(m) for m in r['m']], 'sasu': sy,
                     'twin': [{'val': x['validator'], 'passed': x['passed'], 'n': x['n'], 'nq': x['nq_f'], 'cls': ('A' if x['pre_np'] else '') + ('B' if x['n'] < x['budget'] else '')} for x in twin],
                     'field_pass_rate': sum(x['passed'] for x in g) / len(g),
                     'field_pass_heard_all': (lambda h: (sum(x['passed'] for x in h) / len(h)) if h else None)([x for x in g if not (x['held_c'] - x['heard_c'])])})

for x in rows:
    print(f"\n## {x['race']} {x['world'][:6]} {x['task']} {x['val']} class={x['cls']} k={x['k']} train {'PASS' if x['passed'] else 'fail'} ({x['fc']}) msgs {x['n']}/{x['budget']} nq={x['nq']} held={x['held']} missing={x['missing']}")
    for m in x['msgs']:
        print('     T ', m)
    for s in x['sasu']:
        print(f"   sasu {s['val']} {'PASS' if s['passed'] else 'fail'} n={s['n']} nq={s['nq']} slot_yield={s['slot']} tail_yield={s['tail']} missing={s['missing']}")
        for m in s['msgs']:
            print('     S ', m)
    print(f"   twin train: {x['twin']}  field pass {x['field_pass_rate']:.2f}; field pass when all held heard {x['field_pass_heard_all']}")
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', f'affected_{TAG}.json'), 'w'), indent=1, default=list)
c = collections.Counter()
for x in rows:
    for ch in x['cls']:
        c[ch] += 1
print('\nclass counts (runs):', dict(c), 'runs:', len(rows))
