"""(c) Trigger-condition exposure of v8-only purchase/approval packages in race-49/50 transcripts.
R1/B5: order-stage (post-cart) message whose reply matches v8 HOLD_REPLY (agent_v8.py:165).
D2 order_proven (13136; called at a refuse call 13662, finish 12938, late ruled decline 13657): every decline.
R2 late_review (12479; at a refuse call with <= late_refuse_steps=5 left, 13664).
late_ruled_decline (13653-13660; buy with 1 <= left <= max(hold_steps=2, tail+2)) - context for R2/V2.
Step limit per task = largest step_count any field episode used (proxy for the stated limit)."""
import sys, re, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
from d3v1 import needs_of, keyed, words
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
HOLD = re.compile(r"^\s*(?:(?:no|nope|nah)\b(?=\s*(?:[.,!;:—-]|$|thanks?\b|thank you\b|way\b))|wait\b|hold on\b|stop\b)|\b(?:don'?t|do not|please don'?t) (?:order|buy|check out|go ahead|proceed|place)\b|\bnot yet\b|\binstead\b|\bchange (?:it|that|the|my)\b", re.I)
APPROVE = re.compile(r"approv|go ahead|shall i|may i|okay to|ok to|all right to|ready to ship|do you approve|confirm|happy for me|good to go", re.I)
for name, cp, op in (('race49', D + 'c49.pkl', D + 'o49.pkl'), ('race50', D + 'c50.pkl', D + 'o50.pkl')):
    eps = dlg.episodes(cp); obs = pickle.load(open(op, 'rb'))
    lim = collections.defaultdict(int); fieldpass = collections.Counter(); declpass = collections.Counter(); orderpass = collections.Counter()
    for e in eps:
        if e['missing']: continue
        lim[e['task']] = max(lim[e['task']], e['steps'])
        fieldpass[e['task']] += e['passed']
        if e['passed'] and e['term'] == 'declined': declpass[e['task']] += 1
        if e['passed'] and e['term'] == 'placed_order': orderpass[e['task']] += 1
    decline_correct = {t for t in declpass if declpass[t] >= 2 and orderpass[t] == 0}
    # R1
    post = [(e['agent'], m) for e in eps if not e['missing'] for m in e['msgs'] if not m['precart'] and not m['q']]
    hold = [(a, m['reply']) for a, m in post if HOLD.search(m['reply'])]
    appr = [(a, m) for a, m in post if APPROVE.search(m['text'])]
    allrep = [m['reply'] for e in eps if not e['missing'] for m in e['msgs']]
    print(f'== {name}: decline-correct tasks {sorted(decline_correct)}; field order-stage messages {len(post)} (approval-worded {len(appr)}), '
          f'HOLD_REPLY matches among their replies {len(hold)}; HOLD_REPLY matches among all replies {sum(bool(HOLD.search(r)) for r in allrep)}/{len(allrep)}')
    print('   approval-worded order-stage replies by class:', dict(collections.Counter(m['kind'] for a, m in appr)))
    for ag in ('train', 'sasu_v8'):
        g = [e for e in eps if not e['missing'] and e['agent'] == ag]
        if not g: continue
        st = collections.Counter()
        for e in g:
            left = lim[e['task']] - e['steps']
            if e['term'] == 'declined':
                st['declines'] += 1
                st['declines_on_task_with_field_pass'] += fieldpass[e['task']] > 0
                st['declines_on_decline_correct_task'] += e['task'] in decline_correct
                st['declines_left<=5 (late_review window)'] += left <= 5
            if e['term'] == 'placed_order':
                st['orders'] += 1
                if left <= 3:
                    st['orders_left<=3 (late_ruled_decline window)'] += 1
                    st['  of which passed'] += e['passed']
                    o = obs.get((ag, e['run'], e['task']))
                    if o and o['basket']:
                        needs = [n for m in e['msgs'] for n in needs_of(m['reply']) if m['kind'] not in ('confused', 'pacing')]
                        contra = False
                        for prop, val, item in needs:
                            if not val or re.search(r'\d|least|most|over|under', val): continue
                            for l in o['basket']:
                                if l not in o['recs']: continue
                                pairs, text = o['recs'][l]
                                if not (words(item) & words(text)): continue
                                ks = [v for k, v in pairs.items() if keyed({k: v}, prop)[0]]
                                if ks and not any(words(val) <= words(v) or words(v) <= words(val) for v in ks): contra = True
                        st['  passed with a heard need contradicted by an exact key (false rule-out proxy)'] += contra and e['passed']
                        st['  failed with a heard need contradicted by an exact key'] += contra and not e['passed']
        print(f'   {ag}: ' + '; '.join(f'{k} {v}' for k, v in st.items()))
