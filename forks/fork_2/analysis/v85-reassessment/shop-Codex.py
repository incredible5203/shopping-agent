"""Fresh checkout controls using the existing local store and a quantity-delta interface."""
from pathlib import Path
from itertools import product
from copy import deepcopy
import json, sys, runpy
J=Path(__file__).parent
P=runpy.run_path(str(J.parent/'v85-plan/ribbons-Codex.py'))
g=P['g']
g['goods']=[('p-9d148a','gusset','Rigging',194),('p-9d22a1','pin','Fastenings',52)]
forms={'unit':('one gusset',[1]),'same':('three gussets',[3]),'mixed':('two gussets and three pins',[2,3])}
modes={'allowed':('friend tie',True,P['yes']),'above':('friend low',False,P['yes']),
       'no_grant':('friend tie',False,P['info']),'cancel':('friend tie',False,P['cxl'])}
ops=[('place','drop'),('add','remove'),('plus','discard')]

def visit(pair,form,mode,idx,reverse,route):
    kind,buy,turn=modes[mode]
    ep,shop,cart,due=g['start'](pair,*forms[form],kind,[turn])
    name=ep.role('cart')
    assert name=='cart_set'
    options=ops[idx]
    verb='verb_type'
    table=dict(item_id={'type':'string'},quantity={'type':'integer','minimum':1},
               verb_type={'type':'string','enum':list(options[::-1] if reverse else options)})
    schema=dict(type='object',properties=table,required=list(table))
    ep.schemas[name]=deepcopy(schema)
    tool,=[t['function'] for t in ep.tools if t['function']['name']==name]
    tool.update(description='Adjust a basket line.',parameters=deepcopy(schema))
    send=shop.respond
    edits=[]
    def delta(body):
        action=body.get('action')or{}
        if action.get('name')!=name:return send(body)
        args=action['args']
        assert set(args)==table.keys() and args[verb] in options and args['quantity']>=1
        edits.append(args.copy())
        sku=args['item_id']
        n=shop.cart.get(sku,0)+(1 if args[verb]==options[0] else -1)*args['quantity']
        return send(dict(action=dict(name=name,args=dict(item_id=sku,quantity=max(0,n)))))
    shop.respond=delta
    states=g['G']['talk'](ep,[turn])
    ep.run_cart(cart.copy(),[],1)
    target={} if mode=='cancel' else cart
    result=g['B']['end'](ep,shop,route,0,target,buy,due,states,1,mode!='cancel')
    assert tool['parameters']==schema==ep.schemas[name]
    if edits!=[dict(item_id=sku,quantity=n,verb_type=options[0]) for sku,n in target.items()]:
        result['errors'].append('wrong edit')
    result['edits']=edits
    return result

def run(q,arms):
    keys=list(product(forms,modes,range(3),(0,1),('direct','finish')))
    out={}
    for arm in arms:
        pair=g['F']['load'](str(q/f'arms/{arm}.py'))
        rows={'/'.join(map(str,k)):visit(pair,*k)for k in keys}
        for k in keys[::-13]:assert rows['/'.join(map(str,k))]==visit(pair,*k)
        out[arm]=rows
        print(arm,len(rows),sum(not r['errors'] for r in rows.values()),flush=True)
        for k in modes:
            group=[r for n,r in rows.items() if n.split('/')[1]==k]
            print(k,sum(not r['errors'] for r in group),sorted(set(e for r in group for e in r['errors'])),flush=True)
    (q/('shop-'+arms[-1]+'.json')).write_text(json.dumps(out,sort_keys=True))
if __name__=='__main__':
    assert __debug__
    run(Path(sys.argv[1]),sys.argv[2:])
