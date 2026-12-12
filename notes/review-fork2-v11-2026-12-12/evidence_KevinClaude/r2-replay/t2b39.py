"""Resolve the round-1 conflict on t-2b39ddf3c1 with the general engine (real race-50 records, agent's own unspelled+absorb)."""
import sys; sys.dont_write_bytecode=True
import os, pickle, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
eps=pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps50.pkl','rb'))
T='t-2b39ddf3c1'; ACC=['p-2db2f439d7b2','p-9efd67343fbf','p-42e9025428f4','p-9e0f7a92b278']
ITEMS=[("women's flats and heels","Women's Flats and Heels",1,['closure: buckle'])]
V={n:E.Version(n) for n in ('v0','v8','v11')}
g=[e for e in eps if e['task']==T]
def show(tag, e, upto, cart):
    calls=E.calls_of(e['body'])
    for n,ver in V.items():
        ep,_=E.build(ver, calls, upto, ITEMS)
        E.set_cart(ep, cart, calls[upto-1]['step'] if upto else 0)
        r=E.evaluate(ep, cart, {l:1 for l in cart})
        acc={a:(E.safe(ep.ruled_out,a,1) or '') if a in ep.full else 'not read in this episode' for a in ACC}
        print(tag, n, 'keys',r['price_key'],r['stock_key'],'cat',r['cat_key'],'| cart',cart,'cart_sound',r['cart_sound'],'ruled_lines(read)',r['ruled_lines_read'],
              '| basket_faults',r.get('basket_faults','-'),'| late_branch',r.get('late_branch','-'),'proven_basket',r.get('proven_basket','-'))
        print('    ruled_out of the 4 field-accepted listings:', json.dumps(acc))
        for l,d in r['lines'].items(): print('    line',l,json.dumps({k:d[k] for k in ('ruled_out','ruled_out_read','near_hold_gap','states_needs','line_proven','buyable','named') if k in d}))
# 1) train's own states as in faithful_2b39 (run1 after step 32 with p-42e9 in cart; run0 after step 35 with p-2db2)
for run,upto_step,cart in ((1,32,'p-42e9025428f4'),(0,35,'p-2db2f439d7b2')):
    e=[e for e in g if e['agent']=='train' and e['run']==run][0]
    calls=E.calls_of(e['body']); upto=max(k for k,c in enumerate(calls) if c['step']<=upto_step)+1
    show(f'train run{run} @step{upto_step}', e, upto, {cart:1})
# 2) every passing order episode at its final checkout
for e in sorted(g,key=lambda e:(e['agent'],e['run'])):
    b=e['body']
    if not b['passed'] or b['termination_code']!='placed_order': continue
    calls=E.calls_of(b); k=E.final_buy(calls); cart=E.cart_at(calls,k)
    show(f"{e['agent']} run{e['run']} final", e, k, cart)
