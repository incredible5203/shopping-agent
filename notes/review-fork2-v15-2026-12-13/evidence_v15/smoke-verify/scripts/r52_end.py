import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import collections, json
R='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
runs=load_race(R, {'train':'06b1d546-b2a6-7e6d-8000-5092ead76fef','sasu':'06b18422-cab0-7988-8000-c61201e76116'})
MSG={'ask_shopper','BuyerSay','message'}
CART={'hold_item','HoldToBasket','stash_to_basket'}
def kind(c):
    n=c['tool_name']; a=c.get('args') or {}
    if n in MSG: return 'msg'
    if n in CART: return 'cart'
    if n=='pass_request': return 'decline'
    if n=='order_item': return 'buy'
    if n=='TaskWrapUp': return 'buy' if a.get('LookupUsing')=='commit' else 'decline'
    if n=='order_end': return 'buy' if a.get('lookup_using')=='checkout' else 'decline'
    return 'other'
stat=collections.Counter(); pre=collections.Counter(); after=collections.Counter(); after_runs=collections.Counter(); after_pass=collections.Counter()
dec_cat=collections.Counter(); exam=[]
for r in runs:
    seq=[]
    for s in r['steps']:
        for c in s.get('calls') or []:
            seq.append((kind(c), c, s))
    kinds=[k for k,_,_ in seq]
    has_buy='buy' in kinds; has_dec='decline' in kinds
    # final finishing action
    fin=[i for i,k in enumerate(kinds) if k in ('buy','decline')]
    last=kinds[fin[-1]] if fin else None
    a=r['agent']
    stat[(a,'final_'+str(last))]+=1
    if last=='decline':
        dec_cat[(a, r['fb'].get('failure_category'))]+=1
        i=fin[-1]
        if i>0 and kinds[i-1]=='msg':
            pre[a]+=1; exam.append((a, r['item'], seq[i-1][1].get('args')))
    # messages after last cart write
    carts=[i for i,k in enumerate(kinds) if k=='cart']
    if carts:
        lc=carts[-1]
        m=[i for i in range(lc+1, len(kinds)) if kinds[i]=='msg']
        if m:
            after[a]+=len(m); after_runs[a]+=1; after_pass[a]+= r['verdict']=='passed'
print('final action by agent', sorted(stat.items()))
print('decline failure categories', dict(dec_cat))
print('runs whose final decline directly follows a message', dict(pre))
for e in exam: print('  ', e[0], e[1], json.dumps(e[2])[:200])
print('messages after last cart write: msgs', dict(after), 'runs', dict(after_runs), 'passed', dict(after_pass))
