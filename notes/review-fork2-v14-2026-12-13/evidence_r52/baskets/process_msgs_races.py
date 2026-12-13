"""Process-type messages (telling / explaining / showing / status / confirming, not asking for a property: no
'What|Which X would you like' form and not a 'How would/should ... ?' or 'Could you tell me ...' preference question)
per run, train vs sasu_v8, races 50-52; tasks where train sent more of them than sasu_v8, with both agents' passes
and item-property questions per run. Usage: python3 -I -B process_msgs_races.py RAW..."""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nonq_races as N
ASKING = re.compile(r"^\s*(?:how (?:would|should|do)|could you tell me|what (?:would|does|do)|which|sorry, i couldn't)", re.I)
for raw in sys.argv[1:]:
    runs = N.load(raw)
    for r in runs:
        r['proc'] = [m for m in r['nonq'] if not ASKING.search(m)]
        r['questions'] = len(r['msgs']) - len(r['proc'])
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    print('=====', raw.split('/')[-2])
    for ag in ('train', 'sasu_v8'):
        mine = [r for r in runs if r['agent'] == ag]
        w = [r for r in mine if r['proc']]
        print(f"  {ag}: runs with a process-type message {len(w)} (passed {sum(r['passed'] for r in w)})")
    tp = sp = 0; tq = sq = 0; n = 0
    for t, g in sorted(by.items()):
        tr = [r for r in g if r['agent'] == 'train']; sv = [r for r in g if r['agent'] == 'sasu_v8']
        if not tr or not sv or sum(bool(r['proc']) for r in tr) <= sum(bool(r['proc']) for r in sv):
            continue
        n += 1; tp += sum(r['passed'] for r in tr); sp += sum(r['passed'] for r in sv)
        tq += sum(r['questions'] for r in tr) / len(tr); sq += sum(r['questions'] for r in sv) / len(sv)
        print(f"    {t} {g[0]['family'][:6]} train pass {sum(r['passed'] for r in tr)}/{len(tr)} sasu pass {sum(r['passed'] for r in sv)}/{len(sv)} | {[m[:80] for r in tr for m in r['proc']][:2]}")
    print(f'  tasks {n}: passes train {tp} vs sasu {sp}; questions per run train {tq / max(n, 1):.2f} vs sasu {sq / max(n, 1):.2f}')
