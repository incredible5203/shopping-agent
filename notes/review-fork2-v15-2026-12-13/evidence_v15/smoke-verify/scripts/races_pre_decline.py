import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import collections, json
RACES={'r50':('/work/_tensor/oro/harvest/race50-2026-12-11/raw','06b1a93e-1129-7e5d-8000-8f587de472cd'),
       'r51':('/work/_tensor/oro/harvest/race51-2026-12-12/raw','06b1c18e-4993-77b8-8000-9f3b3fb20d6a')}
MSG={'userSay','say','message','buyerMessage','MessageBuyer','sayBuyer'}
DEC={'orderStandDown','abstainOrder','refuse','refuseNow','RefuseNow','passOrder'}
BUY={'finalizeNow','finalizeOrder','finalize_order','buy','OrderItem','buyItem'}
CART={'stashToCart','addToCart','set_selection','selectionAdd','HoldSelection','setToCart'}
for rn,(root,tr) in RACES.items():
    runs=load_race(root, {'train':tr,'sasu':'06b18422-cab0-7988-8000-c61201e76116'})
    pre=collections.Counter(); ex=[]; fin=collections.Counter(); after=collections.Counter(); after_runs=collections.Counter(); after_pass=collections.Counter()
    for r in runs:
        seq=[(c['tool_name'], c.get('args')) for s in r['steps'] for c in (s.get('calls') or [])]
        names=[n for n,_ in seq]
        ends=[i for i,n in enumerate(names) if n in DEC|BUY]
        last=names[ends[-1]] if ends else None
        fin[(r['agent'], 'decline' if last in DEC else 'buy' if last in BUY else None)]+=1
        if last in DEC and ends[-1]>0 and names[ends[-1]-1] in MSG:
            pre[r['agent']]+=1; ex.append((r['agent'], r['item'], r['verdict'], (r['fb'] or {}).get('failure_category'), json.dumps(seq[ends[-1]-1][1])[:220]))
        carts=[i for i,n in enumerate(names) if n in CART]
        if carts:
            m=[i for i in range(carts[-1]+1,len(names)) if names[i] in MSG]
            if m: after[r['agent']]+=len(m); after_runs[r['agent']]+=1; after_pass[r['agent']]+= r['verdict']=='passed'
    print('==',rn,'final', dict(fin), 'pre-decline message runs', dict(pre), '| msgs after last cart write', dict(after), 'runs', dict(after_runs), 'passed', dict(after_pass))
    for e in ex: print('   ', e)
