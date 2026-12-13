"""List every unheard held-back pair of train and sasu_v8 on several-item and one-item tasks with a pass, with the
messages that asked that item (property lists in order) and the replies; plus every pacing reply followed by a
message that did not re-ask, with that next message. Usage: python3 -I -B unheard_cases.py runs52.pkl [WORLD]"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, hear as H, heldpairs as HP
D, runs, by, tasks = HP.D, HP.runs, HP.by, HP.tasks
cat, held = HP.cat, HP.held
world = sys.argv[2] if len(sys.argv) > 2 else ''
for r in sorted(runs, key=lambda r: (tasks[r['task']]['shape'] < 2, r['task'], r['agent'], r['validator'])):
    if r['agent'] not in ('train', 'sasu_v8') or tasks[r['task']]['npass'] == 0 or not r['family'].startswith(world):
        continue
    cats = sorted({cat.get(x) for x in tasks[r['task']]['accepted']} - {None})
    miss = [(c, p) for c, p in sorted(held[r['task']]) if (c, p) not in r['heard_pairs']]
    pf = HP.pacing_followups(r)
    if not miss and 'pacing, next message moved on' not in pf:
        continue
    print(f"== {r['task']} {r['family'][:6]} shape {tasks[r['task']]['shape']} {r['agent']} {r['validator'][:6]} {'PASS' if r['passed'] else 'fail'} {r['category']} | unheard {miss} | {pf}")
    for s, msg, rep, kind, props in r['replies']:
        ic = H.item_cat(msg, cats) if len(cats) > 1 else cats[0]
        print(f"   [{s}] ({ic or '-'}) {HP.ordered_props(msg) or msg[:110]} -> {kind}: {rep[:90]}")
