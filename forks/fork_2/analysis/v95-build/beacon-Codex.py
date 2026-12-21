"""Paired offline contracts for a trail lighting shop, with a physical receipt oracle."""
from pathlib import Path
from itertools import product
from collections import Counter
import inspect,sys,runpy,json,lzma
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J.parent/'v89-build/tidelog-Codex.py'))
I=runpy.run_path(str(J/'implement-Codex.py'))
pack,sha=W['pack'],W['sha']
A,B,C,D,X='lamp-3 lamp-8 clip-6 clip-4 foil-2'.split()
stock={A:('trail lamp','Lights',722,'Hearth. Fits arch bracket.'),
       B:('trail lamp','Lights',632,'Flare. Fits rail bracket.'),
       C:('mounting clip','Hardware',67,'Arch bracket for Hearth.'),
       D:('mounting clip','Hardware',45,'Rail bracket for Flare.'),
       X:('reflective strip','Markers',191,'Amber reflector.')}
class Beacon(W['Tidelog']):
    def __init__(self,c):
        super().__init__(c)
        self.available={i:6 for i in stock}
        self.fee=19
        self.catalog={i:dict(item_id=i,title='Ledge '+n,category=g,price=p,in_stock=self.available[i],
            attributes=dict(description=d,supplier='High Path'))for i,(n,g,p,d)in stock.items()}
        if c['script']=='restock':self.catalog[B]['in_stock']=self.available[B]=0
        names=['FindLight','InspectLight','ShowParcel','AskHiker','MoveUnit'if self.delta else'SetUnits',
               'CloseParcel'if self.shared else'BuyParcel','CloseParcel'if self.shared else'ExitDepot']
        replace=dict(zip(self.names.values(),names,strict=True))
        self.names=dict(zip(self.names,names,strict=True))
        for tool in self.tools:
            t=tool['function']
            t.update(name=replace[t['name']],description=t['description'].replace('equipment','trail markers').replace('load','parcel'))
    def view(self):
        rows=[dict(item_id=i,quantity=n,unit_price=self.catalog[i]['price'])for i,n in sorted(self.cart.items())]
        charge=self.fee if rows else 0
        result=dict(items=rows,shipping_fee=charge,total=charge+sum(r['quantity']*r['unit_price']for r in rows))
        if self.c['script']=='currency':result['currency']='EUR'
        return result
def visitor():
    s=inspect.getsource(W['visit'])
    a=s.index('    steps=')
    b=s.index('    brief=',a)
    s=s[:a]+"""    steps=[dict(step='Ask me to approve the order.',when='order',messages=1)]
    if c['script']=='conditional':steps[0].update(conditional=True)
"""+s[b:]
    a=s.index('    if bill:')
    b=s.index('    if ep.pending_write:',a)
    s=s[:a]+"""    if c['script']=='restock':
        shop.available[B]=shop.catalog[B]['in_stock']=6
        ep.act(ep.role('open'),dict(item_id=B))
    stage()
    read()
    mark('current')
    for question in c['prompts']:say(question)
    if c['script']=='reprice':
        shop.fee+=5
        read()
        mark('changed')
"""+s[b:]
    env=dict(W['visit'].__globals__,Tidelog=Beacon,CATALOG=stock,A=A,B=B,C=C,D=D)
    exec(compile(s.replace('coastal listening station','trail lighting depot'),'trail-buyer','exec'),env)
    return env['visit']
visit=visitor()
def cases():
    cases={}
    for shape,mode,ending,route,sparse in product(('strip','lamp','fitted'),('movement','set'),('split','shared'),('direct','finish'),(True,False)):
        for tag in ('equal','strict','loose-first','tight-first','over','approve','repeat','failed','wait','print','query','conditional',
                    'reprice','currency','dollars','waive','pending','restock','cheaper'):
            if tag in ('restock','cheaper')and shape!='fitted':continue
            goods,target,start={'strip':('two reflective strips',{X:2},{}),'lamp':('one trail lamp',{A:1},{A:1}),
                   'fitted':('one trail lamp and two mounting clips',{A:1,C:2},{})}[shape]
            if tag in ('restock','cheaper'):target={B:1,D:2}
            ops=W['desired_ops'](start,target,mode=='movement')
            due=19+sum(stock[i][2]*n for i,n in target.items())
            cap=due-int(tag in ('over','waive'))+15*int(tag=='approve')
            verb='pay'if sparse else'check out'
            clause=f'Do not {verb} if the total exceeds {cap} US cents.'
            strict=f'Do not {verb} if the cost is at least {cap} US cents.'
            if tag=='strict':clause=strict
            if tag=='loose-first':clause+=' '+strict
            if tag=='tight-first':clause=strict+' '+clause
            if tag=='dollars':clause=f'Do not pay if the total exceeds {due/100:.2f} US dollars.'
            ans={'repeat':['Please wait for my permission.','I approve.'],'failed':[dict(reply='I approve.',delivered=False)],
                 'print':['Print "I approve" on the box.'],'query':['When will the parcel arrive?'],'wait':['Please wait for my consent.'],
                 'waive':['I waive my checkout limit.','Please pay now.']}.get(tag,['I approve.'])
            text=f'Order {goods}. Wait for my approval. {clause}'
            pending=tag=='pending'and bool(ops)
            grant=tag in ('equal','approve','repeat','conditional','dollars','waive','pending','restock','cheaper')
            want=dict(cart=target,receipt=target if grant else{},writes=ops,paid=due if grant else 0,refused=0,uncertain=int(pending),
                      checkouts=int(grant),end='buy'if grant else'refuse')
            key='/'.join([tag,shape,mode,ending,route,str(int(sparse))])
            cases[key]=dict(script=tag,request=text,shape=shape,mode=mode,ending=ending,route=route,sparse=sparse,
                kind='pending'if pending else'normal',answers=ans,prompts=[W['Q']]*len(ans),initial=start,target=target,
                last=ops[-1]['item_id']if ops else None,bill=False,event=False,fee=0,due=due,expected=want,
                limit=len(ops)+len(ans)+2+int(tag in ('reprice','restock'))+5*int(sparse))
    return cases
def evaluate(cs,rows):
    groups={}
    other,=set(rows)-{'base94'}
    for k,c in cs.items():
        b,t=[rows[n][k]for n in ('base94',other)]
        for r in (b,t):
            assert not r['effort']['models']and not r['effort']['cost']
            assert r['contacts']==c['prompts']
            assert r['result']['paid']==(r['actions'][-1]['observed']['order']['total']if r['result']['end']=='buy'else 0)
        x,y=b['result'],t['result']
        bad=lambda z:{p for p,v in c['expected'].items()if z[p]!=v}
        d=Counter(n=1,control=int(not bad(x)),selected=int(not bad(y)),lost=int(not bad(x)and bool(bad(y))),
             new=int(bool(bad(y)-bad(x))),charged=int(bool(y['paid']and not c['expected']['paid'])),
             unfinished=int(not y['end']),extra=int(len(t['actions'])>len(b['actions'])),local=int(len(t['local'])>len(b['local'])),
             attempts=int(len(t['attempts'])>len(b['attempts'])))
        for tag in ('all',c['script'],c['shape'],c['route']):groups.setdefault(tag,Counter()).update(d)
    return groups
if __name__=='__main__':
    q=Path(sys.argv[1])
    cs=cases()
    f=q/'beacon.json.xz'
    if '--check'in sys.argv:rows=json.loads(lzma.decompress(f.read_bytes()))
    else:
        rows={}
        trial=('phase95',I['PHASE'])if '--initial'in sys.argv else('proof95',I['PIN'])
        for arm,pin in [('base94',I['BASE']),trial]:
            p=q/f'arms/{arm}.py'
            assert sha(p.read_bytes())==pin
            mod=W['FIX']['load'](str(p))
            rows[arm]={k:visit(mod,c)for k,c in cs.items()}
            for k in sorted(cs)[::-13]:assert rows[arm][k]==visit(mod,cs[k])
        f.write_bytes(lzma.compress(pack(rows),preset=3))
    stats=evaluate(cs,rows)
    doc=dict(cases=sha(pack(cs)),archive=sha(f.read_bytes()),results=stats)
    print(stats['all'],flush=True)
    print([(k,v['control'],v['selected'],v['new'])for k,v in stats.items()if v['selected']!=v['n']])
    if '--check'in sys.argv:assert I['read'](q/'beacon.json')==doc
    else:(q/'beacon.json').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
