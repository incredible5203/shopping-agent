"""On tasks where train sent more non-question messages than sasu_v8: item-property questions per run, train vs
sasu_v8 (does the extra message replace a question?). Races given. Usage: python3 -I -B nonq_questions.py RAW..."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nonq_races as N
for raw in sys.argv[1:]:
    runs = N.load(raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    tq = sq = tn = sn = tm = sm = 0; ntask = 0
    for t, g in by.items():
        tr = [r for r in g if r['agent'] == 'train']; sv = [r for r in g if r['agent'] == 'sasu_v8']
        if not tr or not sv or sum(bool(r['nonq']) for r in tr) <= sum(bool(r['nonq']) for r in sv):
            continue
        ntask += 1
        tq += sum(len(r['msgs']) - len(r['nonq']) for r in tr) / len(tr); sq += sum(len(r['msgs']) - len(r['nonq']) for r in sv) / len(sv)
        tm += sum(len(r['msgs']) for r in tr) / len(tr); sm += sum(len(r['msgs']) for r in sv) / len(sv)
    print(raw.split('/')[-2], f'tasks {ntask}: questions per run train {tq / max(ntask, 1):.2f} vs sasu {sq / max(ntask, 1):.2f}; messages per run train {tm / max(ntask, 1):.2f} vs sasu {sm / max(ntask, 1):.2f}')
