"""Cross reply wording independently and change both noun and attribute widths."""
from pathlib import Path
import sys,itertools
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
ITEMS=[('mat','edge finish','stitched','raw'),('travel case','handle type','telescopic','fixed')]
def forms(f):
    p=f'Check my {f} preference with me.'
    return {
        'explicit':('single',p),
        'polite':('single','Please '+p[0].lower()+p[1:]),
        'first':('single',p),
        'new limit':('single',p),
        'synonym':('retain',p.replace(f,'design')),
        'repeat':('retain',p+' '+p),
        'list':('both',p+' Check my color preference with me.'),
        'unknown duty':('both','Check my color preference with me. I want a reply about the design.'),
        'qualified':('retain','Only if I return, '+p[0].lower()+p[1:]),
        'withdrawn':('retain',p+' Ignore my previous sentence.'),
        'example':('retain','Here is an example. '+p),
        'vendor':('retain',p.replace('with me','with the seller')),
        'separate':('retain',p+' You have to get approval for the final amount.'),
        'denial':('retain',p+' I do not want any questions.'),
        'clarify':('retain',p+' If unsure, wait until I decide.'),
        'one part':('retain',p.replace(f,f.split()[0]))}
def run(a):
    rows=[]
    m=store.load(a)
    for prod in ITEMS:
        for style,(intent,request) in forms(prod[1]).items():
            base=scope.h.run_one
            def enter(*args,**kw):
                edit=kw['edit']
                def adjust(s):
                    edit(s)
                    noun=prod[0]
                    s['query']={
                        'first':f'{request} Order a new {noun} under 6000 cents. You have 30 steps.',
                        'new limit':f'I need a new {noun}. My budget is 6000 cents. {request} You have 30 steps and up to 1 message.',
                    }.get(style,s['query'])
                return base(*args,**dict(kw,edit=adjust))
            for flip,tolerant,reply in itertools.product((0,1),repeat=3):
                def capture(mod,sid,**kw):
                    original=kw['edit']
                    def prepare(s):
                        original(s)
                        clause=f'Ask me about my {prod[1]} before ordering.'
                        assert s['query'].count(clause)==1
                        s['query']=s['query'].replace(clause,request)
                    z=enter(sid,source=str(A),module=mod,stub_class=kw['stub_class'],edit=prepare,keep=True)
                    assert not z['crashes'] and z['steps']<=z['max_steps'] and z['messages']<=1
                    msgs=[e for e in z['log'] if e['tool']=='ShopperMessage']
                    assert len(msgs)==z['messages']
                    text=next(iter(msgs[0]['args'].values())) if msgs else ''
                    f=z['final'] or {}
                    return dict(request=request,question=text,reply=str(msgs[0]['observation']) if msgs else '',
                        observed=z['need_disclosed'],grade=z['grade'],end=f.get('decision','open'),
                        lines=json.dumps(f.get('lines',{}),sort_keys=True),amount=f.get('total',''),steps=z['steps'],
                        contacts=z['messages'],calls=z['model_calls'],cost=z['stub_cost'],seconds=z['fake_seconds'],
                        actions=sha(json.dumps([(e['tool'],e['args']) for e in z['log']],sort_keys=True).encode())[:20])
                with patch.object(scope.products,'record',capture):
                    x=dict(style=style,**scope.products.one(m,prod,0,reply,flip,tolerant))
                q=x['question'].casefold()
                x['covered']=x['field'] in q and (intent!='both' or 'color' in q)
                rows.append(dict(arm=a,intent=intent,**x))
    print(a,len(rows),Counter((r['intent'],r['grade'],r['covered']) for r in rows),flush=True)
    return rows
if __name__=='__main__':
    assert __debug__
    transfer,scope,store=setup(Path(sys.argv[1]))
    with ProcessPoolExecutor(2) as pool:
        save('extra.csv',sum(pool.map(run,['B','R']),[]))
