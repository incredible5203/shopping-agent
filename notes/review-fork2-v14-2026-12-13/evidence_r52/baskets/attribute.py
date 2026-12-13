"""Mechanism label for each train failed several-item run on a task sasu_v8 passed (race 52), from the data:
  reserve      : the run sent a process-type message (not a property question) and sasu_v8 sent none on the task,
                 and some held-back pair was listed but met a pacing reply that was not re-asked
  shared-reserve+pacing : both agents sent a process-type message on the task; a held pair went unheard after pacing
                 or was not listed
  not listed   : the item was asked but the held property was never listed
  one-property pick : the item got a single-property question naming another property
  choice       : every held pair heard (or none exists), a wrong line chosen with the accepted listing shown/opened
Usage: python3 -I -B attribute.py runs52.pkl"""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heldpairs as HP, hear as H, classify as CL
runs, by, tasks, cat, held = HP.runs, HP.by, HP.tasks, HP.cat, HP.held
ASK = re.compile(r"^\s*(?:how (?:would|should|do)|could you tell me|what|which|sorry, i couldn't)", re.I)


def proc(r):
    return [x for x in r['replies'] if not HP.ordered_props(x[1]) and not ASK.search(x[1])]


out = collections.Counter()
for r in sorted(runs, key=lambda r: (r['family'], r['task'], r['validator'])):
    if r['agent'] != 'train' or r['passed'] or tasks[r['task']]['shape'] < 2:
        continue
    sv = [x for x in by[r['task']] if x['agent'] == 'sasu_v8']
    if not any(x['passed'] for x in sv):
        continue
    cats = sorted({cat.get(p) for p in tasks[r['task']]['accepted']} - {None})
    miss = sorted(held[r['task']] - r['heard_pairs'])
    st = {m: HP.pair_status(r, *m) for m in miss}
    pf = HP.pacing_followups(r)
    mine_proc, sasu_proc = bool(proc(r)), any(proc(x) for x in sv)
    if not miss:
        label = 'choice (all held pairs heard)'
    elif mine_proc and not sasu_proc and 'pacing, next message moved on' in pf:
        label = 'reserve (fork-only): process-type message instead of re-asking a paced question'
    elif mine_proc and sasu_proc:
        label = 'shared order-step reserve + ' + ('pacing not re-asked' if 'pacing, next message moved on' in pf else 'held property not reached') + ' / ' + '; '.join(sorted(set(st.values())))
    elif any(v == 'item asked, property not listed' for v in st.values()):
        single = any(len(HP.ordered_props(x[1])) == 1 and (H.item_cat(x[1], cats) == m[0]) for m in miss for x in r['replies'])
        label = ('one-property pick of another property' if single else 'held property not listed')
    else:
        label = 'other dialogue: ' + '; '.join(sorted(set(st.values())))
    out[label] += 1
    print(f"{r['task']} {r['family'][:6]} {r['validator'][:6]} {r['category']:27s} | {label} | unheard {miss} | {st}")
print(dict(out))
