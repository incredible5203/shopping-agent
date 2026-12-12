"""Compact episode viewer: python3 -I view.py TASK [agent ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle, json
from feat import kind, unwrap, cart_lines
HERE=os.path.dirname(os.path.abspath(__file__))
eps=pickle.load(open(os.path.join(HERE,'episodes50f.pkl'),'rb'))
task=sys.argv[1]; agents=sys.argv[2:] or ['train','sasu_v8']
W=int(os.environ.get('W','160'))
def short(o,n=W): s=json.dumps(o,ensure_ascii=False); return s if len(s)<=n else s[:n]+'...'
def title_of(o):
    if isinstance(o,dict):
        t=o.get('title') or o.get('titl'); 
        props=o.get('item_properties') or o.get('facts')
        price=o.get('unit_charge') or o.get('fee') or o.get('price')
        return f"{(t or '')[:70]} | {price} | {short(props,W) if props else ''} | stock={o.get('on_hand', o.get('orderable'))} | fp={short(o.get('fine_print') or o.get('seller_notes_text'),120)}"
    if isinstance(o,str): return o[:W+100]
    return short(o)
for ag in agents:
    for e in sorted([e for e in eps if e['task']==task and e['agent']==ag], key=lambda e:e['run']):
        f=e['f']
        print(f"===== {ag} run{e['run']} val={e['validator'][:6]} eid={e['eid']} -> {f['cat']} {f['term']} steps={f['steps']} cart={f['cart']}")
        for s in e['body']['interaction']:
            for c in s['calls']:
                c['_msg']=s.get('message') is not None
                k=kind(c); o,ev,ref=unwrap(c.get('observation')); a=c.get('args') or {}
                si=s['step_index']
                if k=='search':
                    items=(o.get('page_found_items') or o.get('records') or []) if isinstance(o,dict) else []
                    if not any(k2 in a for k2 in ('next_marker','pageNumberNum','rowFromRow')) or a.get('pageNumberNum')==1:
                        print(f"{si:3d} SEARCH {short({k2:v2 for k2,v2 in a.items() if k2 not in ('searchHow','lookupMethod','pageNumberNum')},110)} -> {len(items)}")
                elif k=='read': print(f"{si:3d} READ {short(a,60)} {title_of(o['value'] if isinstance(o,dict) and set(o)=={'value'} else o)}")
                elif k=='compare':
                    items=(o.get('page_found_items') or o.get('records') or []) if isinstance(o,dict) else (o if isinstance(o,list) else [])
                    print(f"{si:3d} COMPARE {len(items)} ids")
                    if os.environ.get('CMP'):
                        for it in items: print('        ', title_of(it))
                elif k=='message': print(f"{si:3d} MSG  >> {s.get('message')}\n      << {s.get('shopper_message')}")
                elif k in('cart_set','cart_view'): print(f"{si:3d} {k.upper()} {short(a,150)} -> {short(o,220)}")
                elif k in ('finalize','finalize_refused','decline'): print(f"{si:3d} {k.upper()} {short(a,200)} -> {short(o,200)}")
                else: print(f"{si:3d} {k} {c['tool_name']} {short(a,100)} -> {short(o,150)}")
                for x in ev: print(f"      !! EVENT: {x}")
