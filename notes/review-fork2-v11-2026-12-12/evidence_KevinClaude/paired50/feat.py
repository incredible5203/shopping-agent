"""Per-episode features from raw feedback bodies (generic over obfuscated tool names)."""
import re, json, collections, pickle, os
HERE = os.path.dirname(os.path.abspath(__file__))
PID = re.compile(r'^p-[0-9a-f]{12}$')
QTY = re.compile(r'qty|quant|count|amount|units|number|line_?number', re.I)
NOTQ = re.compile(r'price|cost|due|subtotal|charge|total_cost', re.I)

def walk(o):
    st=[o]
    while st:
        x=st.pop()
        if isinstance(x,dict):
            yield x
            st.extend(v for v in x.values() if isinstance(v,(dict,list)))
        elif isinstance(x,list):
            st.extend(v for v in x if isinstance(v,(dict,list)))

def cart_lines(obs):
    best=None
    for d in walk(obs):
        for v in d.values():
            if isinstance(v,list) and v and all(isinstance(r,dict) for r in v) and all(len(r)<=5 for r in v):
                lines=[]
                for r in v:
                    ids=[y for y in r.values() if isinstance(y,str) and PID.match(y)]
                    qs=[y for k,y in r.items() if isinstance(y,int) and not isinstance(y,bool) and QTY.search(k) and not NOTQ.search(k)]
                    if len(ids)!=1 or len(qs)!=1: lines=None; break
                    lines.append((ids[0],qs[0]))
                if lines is not None: best=lines
    return best

def unwrap(o):
    """Return (inner observation, injected events list, refused flag)."""
    if isinstance(o,dict) and set(o)=={'observation','refusal'}:
        return o['observation'], list(o['refusal'] or []), True
    if isinstance(o,dict) and len(o)==2:
        vals=list(o.values())
        for i in (0,1):
            if isinstance(vals[i],list) and vals[i] and all(isinstance(x,str) and ' ' in x for x in vals[i]) and not (isinstance(vals[1-i],list) and all(isinstance(x,str) for x in vals[1-i])):
                return vals[1-i], list(vals[i]), False
    return o, [], False

def kind(call):
    a=call.get('args') or {}; o0=call.get('observation')
    o,ev,ref=unwrap(o0)
    tn=call.get('tool_name','').lower().replace('_','')
    if any(w in tn for w in ('abstain','standdown','refuse','decline','withdraw','passon','skiporder','noorder')): return 'decline'
    if ref: return 'finalize_refused'
    if isinstance(o,str) and len(a)==1 and any(isinstance(v,str) for v in a.values()) and call.get('_msg'): return 'message'
    if isinstance(o,dict) and set(o)=={'error'}: return 'error'
    if isinstance(o,str) and 'id: p-' in o: return 'read'
    if isinstance(o,dict) and not o: return 'empty'
    ks=set(o.keys()) if isinstance(o,dict) else set()
    inner=o
    if isinstance(o,dict) and len(o)==2 and all(isinstance(v,(dict,list)) or isinstance(v,str) for v in o.values()):
        pass
    if ks=={'value'} and isinstance(o['value'],str) and o['value'].startswith('id: p-'): return 'read'
    if ks=={'value'} and any(isinstance(v,str) for v in a.values()) and len(a)==1: return 'message'
    if ks&{'success_flag','accepted'} and not a: return 'finalize'
    if ks&{'success_flag','accepted'} and a: return 'decline'
    if ks&{'page_found_items','records'} and any(isinstance(v,list) for v in a.values()): return 'compare'
    if ks&{'page_found_items','records'}: return 'search'
    if ks&{'basket_lines','selection'} and not a: return 'cart_view'
    if ks&{'basket_lines','selection','count'}: return 'cart_set'
    if ks&{'item_properties','facts','id'} or 'catalog_product_id' in ks: return 'read'
    if ks&{'problem_text','issue_text'}: return 'error'
    return 'other'

def features(body):
    steps=body['interaction']
    msgs=[]; events=[]; cart=None; kinds=collections.Counter(); refusals=[]; seq=[]
    for s in steps:
        for c in s['calls']:
            c['_msg']=s.get('message') is not None
            k=kind(c); kinds[k]+=1; seq.append(k)
            o,ev,ref=unwrap(c.get('observation'))
            for x in ev: events.append((s['step_index'],k,x))
            cl=cart_lines(o) if isinstance(o,(dict,list)) else None
            if cl is not None and k in ('cart_view','cart_set','other'):
                if k=='cart_set' and len(cl)==1 and cart is not None and isinstance(o,dict) and 'basket_lines' not in o and 'selection' not in o:
                    cart=dict(cart); cart.update(dict(cl))
                else:
                    cart=dict(cl)
            if k=='cart_set' and isinstance(o,dict) and set(o)=={'count','id'}:
                cart=dict(cart or {}); cart[o['id']]=o['count']
            if k=='finalize_refused':
                refusals.append(ev)
        if s.get('message') is not None or s.get('shopper_message') is not None:
            msgs.append((s['step_index'], s.get('message'), s.get('shopper_message')))
    cart={i:q for i,q in (cart or {}).items() if q>0}
    return {'passed':body['passed'],'cat':body.get('failure_category') or ('correct' if body['passed'] else 'fail?'),
            'term':body['termination_code'],'steps':body['step_count'],'msgs':msgs,'n_msg':len(msgs),
            'cart':cart,'kinds':kinds,'seq':seq,'refusals':refusals,'events':events,'end':body['end_reason']}

if __name__=='__main__':
    eps=pickle.load(open(os.path.join(HERE,'episodes50.pkl'),'rb'))
    for e in eps: e['f']=features(e['body'])
    pickle.dump(eps,open(os.path.join(HERE,'episodes50f.pkl'),'wb'))
    c=collections.Counter(k for e in eps for k in e['f']['kinds'].elements())
    print(c)
    print(collections.Counter((e['f']['term'], bool(e['f']['cart'])) for e in eps))
