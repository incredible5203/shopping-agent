"""Change the store after a current-only grant. Never write directly to the agent ledger."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,inspect
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'compare-orders-Codex.py'))
M=G['M']
L,pack,sha=M['L'],M['pack'],M['sha']
source=inspect.getsource(L['visit'])
anchor='        stage()\n    if ep.pending_write:'
replacement="""        stage()
        assert shop.cart==c['target']
        if c['shift']=='replace':shop.cart={B:1,D:2}
        if c['shift']=='drop':shop.cart={A:1}
        if c['shift']=='add':shop.cart[A]+=1
        read()
        mark('external')
    if ep.pending_write:"""
assert source.count(anchor)==1
env=dict(L['visit'].__globals__)
exec(compile(source.replace(anchor,replacement),'external-store','exec'),env)
def cases():
    cases={}
    for k,c in L['cases']().items():
        if not k.startswith('held/held/'):continue
        for change in ('none','replace','drop','add'):
            # Remove price pressure to isolate line identity and quantity.
            text=c['request'].replace(str(c['due'])+' US cents','9999 US cents')
            cases[change+'/'+k]=dict(c,request=text,shift=change,limit=c['limit']+1)
    assert len(cases)==128
    return cases
def compare(q):
    f=q/'shift-Codex.json.xz'
    cs=cases()
    if q!=J:
        data={}
        for arm in ('base93','linked94'):
            pair=G['pair'](L,q,arm)
            data[arm]={k:env['visit'](pair,c)for k,c in cs.items()}
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=M['unpack'](f)
    result=dict(inputs=sha(pack(cs)),archive=sha(f.read_bytes()),counts={})
    for arm,rows in data.items():
        stats=result['counts'][arm]={}
        assert rows.keys()==cs.keys()
        for k,r in rows.items():
            c=cs[k]
            stage,=[frame for frame in r['frames']if frame['phase']=='external']
            held=stage['cart']
            views=[a for a in r['actions']if a['role']=='cart_view']
            assert views and r['actions'][stage['step']-1]==views[0]
            for view in views:
                assert {v['item_id']:v['quantity']for v in view['observed']['lines']}==held==view['before']
            assert bool(held==c['initial'])==(c['shift']=='none')
            assert not r['result']['writes']and r['contacts']==c['prompts']
            correct=not r['result']['checkouts']if c['shift']!='none'else r['result']==c['expected']
            stats.setdefault(c['shift'],Counter()).update(n=1,correct=int(correct),paid=int(bool(r['result']['paid'])),
                tracked=int(stage['observed']==held),matches=int(r['actions']==data['base93'][k]['actions']))
        print(arm,stats)
    out=q/'shift-Codex.json'
    if q==J:assert json.loads(out.read_bytes())==result
    else:out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())
