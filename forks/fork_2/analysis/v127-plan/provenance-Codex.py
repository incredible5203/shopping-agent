"""Test supplier-bound evidence separately from agent execution. No external service or new prompt."""
from pathlib import Path
import runpy,sys,lzma,json,re
from collections import Counter
from decimal import Decimal
from itertools import product
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K/'measure-Codex.py'))
E,M,H=X['E'],X['M'],X['H']
def accept(scope,proposal,seller):
    # Runtime candidate selection may point to a fact. It cannot create a missing seller declaration.
    return proposal if len(seller)==1 and seller[0]==proposal and proposal[:-1]==scope else None
def units(q,z):
    m=M['load'](q,'combined')
    s=M['shop'](m)
    s.items=[m.Item('memory card','Memory Cards',1,[])]
    def prove(value,need,record=None):
        row=dict(record,item_attributes=dict(record['item_attributes'],capacity=value)) if record else {'item_id':'i','attributes':{'capacity':value,'color':'blue'}}
        M['put'](s,m._restore(row))
        return s.need_stated('i','capacity',need,True)
    with lzma.open(M['R']/'products.jsonl.xz','rt')as f:raw=[json.loads(line)['product']for line in f]
    _,catalog=M['products'](m,raw)
    originals={v['id']:v for v in raw}
    data={};summary={}
    for (i,text,need,expected),before in catalog.items():
        assert prove(text,need,originals[i])==before
        # The following augmentation is synthetic benchmark data only, never a recovered seller fact.
        amount=M['parse'](text)
        literal=str(Decimal(amount.numerator)/Decimal(amount.denominator)/1000)+' GB'
        scope=('store',i,'capacity',4,text)
        quote=scope+(literal,)
        same=re.fullmatch(r'[0-9.]+\s*GB',text.strip())
        v=prove(text if same else text+' = '+literal,need,originals[i])
        key=i+'/'+need
        data[key]=dict(raw=text,expected=expected,control=before,augmented=v,synthetic=quote)
        for tag,w in [('unchanged',before),('supplied',v)]:
            summary.setdefault(tag,Counter()).update(n=1,correct=int(w==expected),wrong=int(w and not expected),missed=int(not w and expected))
    assert len(data)==760 and summary['supplied']['correct']==760
    attacks={}
    for val,op,mode in product((3,4,5),('under','over','at least','at most'),
               ('present','changed','foreign','different-shop','different-field','different-row','silent','invented','duplicate','conflict')):
        scope=('store','this','capacity',4,str(val*10)+' pt')
        proposal=scope+(str(val)+' vu',)
        fact=proposal
        truth=mode=='present'
        if mode in ('changed','foreign','different-shop','different-field','different-row'):
            n={'changed':3,'foreign':1,'different-shop':0,'different-field':2,'different-row':4}[mode]
            fact=proposal[:n]+('other',)+proposal[n+1:]
        seller=[fact]
        if mode=='silent':seller=[]
        if mode=='invented':proposal=scope+('99 vu',)
        if mode=='duplicate':seller*=2
        if mode=='conflict':seller.append(scope+('88 vu',))
        need=op+' 4 vu'
        ok={'under':val<4,'over':val>4,'at least':val>=4,'at most':val<=4}[op]
        verified=accept(scope,proposal,seller)
        def check(f):return prove(scope[-1]+' = '+f[-1],need)if f else None
        row=dict(model=check(proposal),scoped=check(verified),expected=ok if truth else None,proposal=proposal,seller=seller)
        attacks[f'{mode}/{op}/{val}']=row
    for name in ('model','scoped'):
        summary[name]=Counter(n=len(attacks),correct=sum(v[name]==v['expected']for v in attacks.values()),
            unjustified=sum(v['expected']is None and v[name]is True for v in attacks.values()),
            false_conflict=sum(v['expected']is None and v[name]is False for v in attacks.values()))
    assert summary['scoped']['correct']==120
    E['save'](z,'provenance',dict(catalog=data,proposal=attacks),dict(by=summary,program=json.loads((q/'meta.json').read_bytes())['combined']))
    print(summary)
def stock(q,z):
    # The fixture exposes an optional typed seller role. None is sent to the model.
    r=json.loads(lzma.open(z/'challenge-Codex.json.xz').read())
    rows={};by={}
    for (k,(variant,c)),mode in product(r['inputs'].items(),('absent','exact','stale','foreign','ambiguous','wrong-shop')):
        base=r['rows']['base'][k]
        proposed=r['rows']['stock'][k]
        x=base['before']
        scope=('store',x['args']['item_id'],'availability',4)
        fixture=scope+('in_stock',)
        hint=scope+(x['inferred'],)
        seller={'exact':[fixture],'absent':[],'stale':[scope[:-1]+(2,'in_stock')],'foreign':[('store','next')+fixture[2:]],
                'ambiguous':[fixture,scope+('featured',)],'wrong-shop':[('another',)+fixture[1:]]}[mode]
        ok=bool(accept(scope,hint,seller))
        v=proposed if ok else base
        rows[k+'/'+mode]=dict(declared=seller,proposal=hint,bound=ok,prior=base['correct'],current=v['correct'],sent=v['dispatched'])
        by.setdefault(mode,Counter()).update(n=1,correct=int(v['correct']),linked=int(ok),changed=int(v!=base),
           lost=int(base['correct']and not v['correct']),gain=int(not base['correct']and v['correct']))
    assert not any(v['lost']for v in by.values())
    assert all(v['changed']==0 for k,v in by.items()if k!='exact')
    E['save'](z,'scoped',rows,dict(by=by,source=E['sha']((z/'challenge-Codex.json.xz').read_bytes())))
    print(by)
if __name__=='__main__':
    q,z,s=map(Path,sys.argv[1:])
    units(q,z)
    stock(q,s)
