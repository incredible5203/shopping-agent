import gzip, json, glob, collections, sys, os, re
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/race52-2026-12-13/raw2/'
AG={'train':'06b1d546-b2a6-7e6d-8000-5092ead76fef','sasu_v8':'06b18422-cab0-7988-8000-c61201e76116'}
LIM={'w-8e8aeb57598c':3,'w-0a1d70c91597':2,'w-b8a5cf662217':2}
MSG={'ask_shopper','BuyerSay','message'}; CART={'hold_item','HoldToBasket','stash_to_basket'}
rows=[]
for name,av in AG.items():
    for f in glob.glob(H+f'race/*/{av}/problems.json.gz'):
        d=json.load(gzip.open(f)); b=d.get('body',d)
        for g in b.get('generated_results',[]):
            for it in (g.get('items') or {}).get('items',[]):
                eid=it['episode_result_id']; p=H+f'feedback/{eid[:2]}/{eid}.json.gz'
                if not os.path.exists(p): continue
                fb=json.load(gzip.open(p)); fb=fb.get('body',fb)
                fam=fb['family']; steps=fb['interaction']
                msgs=[]; first_cart=None; last=0
                for s in steps:
                    last=max(last,s['step_index'])
                    for c in s.get('calls') or []:
                        if c['tool_name'] in CART and first_cart is None: first_cart=s['step_index']
                        if c['tool_name'] in MSG: msgs.append((s['step_index'], json.dumps(c.get('args'))[:150]))
                unused=LIM[fam]-len(msgs)
                rows.append(dict(agent=name, fam=fam, task=it.get('item_id'), val=it.get('validator_hotkey','')[:6], n=len(msgs), unused=unused, before_cart=sum(1 for i,_ in msgs if first_cart is None or i<first_cart), after_cart=sum(1 for i,_ in msgs if first_cart is not None and i>=first_cart), term=fb.get('termination_code'), passed=fb.get('passed'), steps=last, msgs=msgs))
c=collections.Counter()
for r in rows:
    if r['unused']>0:
        c[(r['agent'], r['fam'][:6], 'msgs_sent=%d'%r['n'], 'after_cart=%d'%r['after_cart'], r['term'])]+=1
for k,v in sorted(c.items()): print(k,v)
print('runs leaving a message unused:', collections.Counter(r['agent'] for r in rows if r['unused']>0))
print('over limit (unused<0):', collections.Counter(r['agent'] for r in rows if r['unused']<0))
for r in rows:
    if r['unused']>0 and r['agent']=='train':
        print(r['task'], r['fam'][:6], r['val'], r['n'], r['term'], r['passed'], r['steps'], [m[1][:90] for m in r['msgs']])
print('=== sasu_v8 on the same tasks/validators as the train runs that left a message unused')
want={(r['task'],r['val']) for r in rows if r['unused']>0 and r['agent']=='train'}
for r in rows:
    if r['agent']=='sasu_v8' and (r['task'],r['val']) in want:
        print(r['task'], r['fam'][:6], r['val'], 'sent', r['n'], 'before_cart', r['before_cart'], 'after_cart', r['after_cart'], r['term'], r['passed'], [m[1][:80] for m in r['msgs']])
