import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import collections, json, re
R='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
runs=load_race(R, {'train':'06b1d546-b2a6-7e6d-8000-5092ead76fef','sasu':'06b18422-cab0-7988-8000-c61201e76116'})
LIM={'w-8e8aeb57598c':3,'w-0a1d70c91597':2,'w-b8a5cf662217':2}
MSG={'ask_shopper','BuyerSay','message'}
def final(seq):
    for n,a in reversed(seq):
        if n in ('order_item',): return 'buy'
        if n=='pass_request': return 'decline'
        if n=='TaskWrapUp': return 'buy' if (a or {}).get('LookupUsing')=='commit' else 'decline'
        if n=='order_end': return 'buy' if (a or {}).get('lookup_using')=='checkout' else 'decline'
    return None
c=collections.Counter(); texts=collections.Counter(); ex=[]
for r in runs:
    seq=[(cl['tool_name'], cl.get('args')) for s in r['steps'] for cl in (s.get('calls') or [])]
    msgs=[a for n,a in seq if n in MSG]
    for a in msgs:
        t=max([str(v) for v in (a or {}).values()], key=len, default='')
        if re.match(r'\s*Before I (end|choose|place)', t): texts[(r['agent'], t[:40])]+=1
    if len(msgs)<LIM[r['family']]:
        c[(r['agent'], final(seq), r['verdict'])]+=1
        if r['agent']=='train': ex.append((r['item'], r['family'][:6], final(seq), len(msgs)))
print('runs leaving a message unused by (agent, final, verdict)', sorted(c.items()))
print('train examples', ex)
print('gate-template messages', texts.most_common(20))
