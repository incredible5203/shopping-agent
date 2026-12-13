"""Corrected vs frozen reply classes on all accepted replies of a race; cross-reference requirements
('... whatever the listing ...'); effect on train/sasu held-back heard. Usage: python3 -I -B clf_confusion.py PKL"""
import sys, pickle, collections, os, re
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann
runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
c = collections.Counter(); xr = collections.Counter()
for r in runs:
    for m in r['m']:
        c[(m['cls_c'], m['cls_f'])] += 1
        if re.search(r'whatever the listing|by way of a listing|the listing for', m['reply'], re.I):
            xr[(m['cls_c'], m['cls_f'])] += 1
print('=====', os.path.basename(sys.argv[1]))
print('  (corrected, frozen) counts:', sorted(c.items(), key=lambda kv: -kv[1])[:14])
print('  cross-reference replies (corrected, frozen):', dict(xr))
for a in ('train', 'sasu_v8'):
    g = [r for r in runs if r['agent'] == a]
    print(f"  {a}: held-back heard corrected {sum(r['hc'] for r in g)}, frozen {sum(r['hf'] for r in g)}; "
          f"replies naming a held property that the frozen classifier calls no preference: "
          f"{sum(1 for r in g for m in r['m'] if m['cls_c'] == 'req' and m['subj_c'] in r['held_c'] and m['cls_f'] == 'no preference')}")
