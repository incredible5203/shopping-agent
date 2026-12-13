"""Where the held-back property sits in each run's FIRST question about its item (race 52, tasks with a pass):
first / later position / not listed / item never asked; by agent, world and shape. Task-paired sign count of
'listed first' between train and sasu_v8 (per task: train share listed first minus sasu share).
Usage: python3 -I -B first_question.py runs52.pkl"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heldpairs as HP, hear as H
runs, by, tasks, cat, held = HP.runs, HP.by, HP.tasks, HP.cat, HP.held


def first_pos(r, c, p):
    cats = sorted({cat.get(x) for x in tasks[r['task']]['accepted']} - {None})
    for s, msg, rep, kind, props in r['replies']:
        ic = H.item_cat(msg, cats) if len(cats) > 1 else cats[0]
        order = HP.ordered_props(msg)
        if ic != c or not order:
            continue
        return 'first' if order and order[0] == p else 'later' if p in order else 'not listed'
    return 'never asked'


AG = ('train', 'sasu_v8', 'Curlew2')
per_task = collections.defaultdict(lambda: collections.defaultdict(list))
for shape_name, test in (('several', lambda s: s > 1), ('one', lambda s: s == 1), ('any', lambda s: s >= 1)):
    print(f'#### {shape_name}-item tasks')
    for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
        for ag in AG:
            c = collections.Counter()
            for r in runs:
                if r['agent'] != ag or not test(tasks[r['task']]['shape']) or (fam != 'all' and not r['family'].startswith(fam)):
                    continue
                for cc, p in held[r['task']]:
                    pos = first_pos(r, cc, p)
                    c[pos] += 1
                    if shape_name == 'any':
                        per_task[(fam, r['task'], cc, p)][ag].append(pos == 'first')
            n = sum(c.values())
            print(f"  {fam:6s} {ag:8s} pairs {n:3d}  first {c['first']:3d} ({c['first'] / max(n, 1):.0%})  later {c['later']:3d}  not listed {c['not listed']:3d}  never asked {c['never asked']:3d}")
print('#### paired by (task, held pair), train vs sasu_v8: pairs where train listed first more / less often')
for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
    more = less = same = 0
    for (f, t, cc, p), d in per_task.items():
        if f != fam or 'train' not in d or 'sasu_v8' not in d:
            continue
        a = sum(d['train']) / len(d['train']); b = sum(d['sasu_v8']) / len(d['sasu_v8'])
        more += a > b; less += a < b; same += a == b
    print(f'  {fam}: train more {more}, train less {less}, same {same}')
