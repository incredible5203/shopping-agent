"""Independent requests in a supported simulator. Measure question content and purchase separately."""
from pathlib import Path
import sys,itertools
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
NEW=[('notebook','binding','spiral','glued','fastening method'),
     ('bottle','cap','flip','screw','lid design'),
     ('lantern','switch','rocker','touch','control style')]
def forms(f,alias):
    d=f'Ask me about my {f} before ordering.'
    p=f'Check my {f} preference with me.'
    return {
        'direct':('single',d),
        'preference':('single',p),
        'polite':('single','Please '+p[0].lower()+p[1:]),
        'case':('single',p.upper()),
        'price first':('single',p),
        'short order':('single',p),
        'new budget':('single','Please '+p[0].lower()+p[1:]),
        'unscoped':('retain',p),
        'indirect':('single',f'Find out which {f} I need, so ask me first.'),
        'synonym':('retain',f'Please check my {alias} preference with me.'),
        'not addressed':('retain','Check my color preference.'),
        'negative':('retain','Do not check my color preference with me.'),
        'joint':('both',f'Check my color and {f} preference with me.'),
        'other field':('both',f'Check my color preference with me. Ask me about my {f}.'),
        'duty before':('both',f'I need you to get my choice of {alias}. Ask me about color.'),
        'duty after':('both',f'Ask me about color. I want you to obtain my {alias} decision.'),
        'duty reverse':('both',d+' I need you to get my choice of hue.'),
        'preference extra':('both',f'Check my color preference with me. I need you to get my choice of {alias}.'),
        'preference reverse':('both',p+' I need you to obtain my choice of hue.'),
        'joint message':('both',f'Check my color preference with me. I want a message covering my {alias}.'),
        'joint reverse':('both',p+' I want a message covering my choice of hue.'),
        'another wish':('both',f'Check my color preference with me. I want a reply on my {alias}.'),
        'another choice':('both',p+' I need a reply about hue.'),
        'prior choice':('both',f'I need a reply about {alias}. Check my color preference with me.'),
        'revision':('retain',f'Check my color preference with me. I want {alias} instead.'),
        'permission':('retain',p+' I want permission before paying.'),
        'conditional':('retain',p+' If necessary get a decision on hue.'),
        'two checks':('both',p+' Check my color preference with me.'),
        'correction':('retain',f'Check my color preference with me. Correction, I meant {alias}.'),
        'different owner':('retain',f'Check my {f} preference with the seller.')}
def cases():
    for prod in NEW:
        for style,(intent,request) in forms(prod[1],prod[4]).items():
            for flip,tolerant in itertools.product((0,1),repeat=2):
                yield prod,style,intent,request,flip,tolerant,(flip+tolerant)%2

def run(a):
    m=store.load(a)
    rows=[]
    for prod,style,intent,request,flip,tolerant,reply in cases():
        base=scope.h.run_one
        def enter(*args,**kw):
            edit=kw['edit']
            def adjust(s):
                edit(s)
                noun=prod[0]
                s['query']={
                   'price first':f'My budget is 6000 cents. Choose one new {noun}. {request} You have 1 message.',
                   'short order':f'{request} Buy a new {noun} under 6000 cents. You have at most 1 message.',
                   'new budget':f'I want a new {noun}. {request} My budget is 6000 US cents. You have up to one message.',
                   'unscoped':f'Buy a new {noun}. {request} I want a reply about another detail. You have one message.',
                }.get(style,s['query'])
            return base(*args,**dict(kw,edit=adjust))
        with patch.object(scope,'requests',lambda field:{style:request}),patch.object(scope.h,'run_one',enter):
            x=scope.one(m,prod[:4],style,flip,tolerant,reply)
        f=x['field']
        q=x['question'].casefold()
        contains=f in q and (intent!='both' or 'color' in q)
        x['covered']=contains
        rows.append(dict(arm=a,intent=intent,**x))
    print(a,len(rows),Counter((r['intent'],r['grade'],r['covered']) for r in rows),flush=True)
    return rows

if __name__=='__main__':
    assert __debug__
    transfer,scope,store=setup(Path(sys.argv[1]))
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(run,sys.argv[2:] or ['B','X','L','Y','G','P','GP','C','R']),[])
    save('wording.csv',rows)
