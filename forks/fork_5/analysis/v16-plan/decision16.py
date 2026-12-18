"""Preserve entire, explicit exclusions and test the final independent units."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import closed16
from closed16 import *

prior_code=closed16.variant
def variant(arm):
    code=prior_code(arm.replace('Y','F'))
    if 'Y' in arm:
        m=r"                        and re.fullmatch(r'(?:no|avoid) '+re.escape(value),reply,re.I)):"
        assert code.count(m)==1
        code=code.replace(m,r"""                        and re.fullmatch(r'(?:no|(?:please )?avoid) '+re.escape(value)
                                         + r'(?:(?: or |, only )[A-Za-z][A-Za-z-]{1,23})?',reply,re.I)):""")
        m="entry['need'] = key + ': ' + reply.lower()"
        assert code.count(m)==1
        code=code.replace(m,"entry['need'] = key + ': ' + reply.lower().removeprefix('please ')")
    assert len(code.encode())<900000
    return code

def collect(name,arm):
    with patch.object(trial16,'variant',variant):return trial16.collect(name,arm)
def review(name,arms):
    with patch.object(closed16,'variant',variant):return closed16.review(name,arms)
def seller(a,tag):
    obj=stores.Store(a,'other-property')
    first,last=obj.view['opening']['results']
    first['attributes']['finish']='matte'
    first['seller']='foreign'
    last['attributes']['finish']='satin'
    last['seller']='local'
    if tag=='matching':first['seller']='local'
    if tag=='folded':first['seller']='LOCAL'
    if tag=='missing':del first['seller']
    if tag=='nested':first['attributes']['seller']=first.pop('seller')
    if tag=='compound':first['seller']='overseas outlet'
    if tag=='ambiguous':first['attributes']['seller']='local'
    if tag=='untyped':first['seller']=None
    original=a.Loom.reconsider_edit
    def inject(q,args):
        q.items[0].told=[{'unrelated':'weight: standard','negative':'seller: not local',
                          'multiple':'seller: local or foreign','other':'seller: foreign'}.get(tag,'seller: local')]
        if tag=='absent':q.items[0].told=[]
        if tag!='initial':q.items[0].musts=[]
        if tag=='dropped':q.items[0].dropped=q.items[0].told.copy()
        return original(q,args)
    with patch.object(a.Loom,'reconsider_edit',inject):
        r=base.w.run(a,tag,factory=lambda *args:obj)
    assert len(r['terminal'])==1 and r['paid']+r['unknown']<=48855
    return dict(outcome=r['outcome'],offers=obj.offers,cart=obj.actual,contacts=r['contacts'],actions=r['actions'],
                paid=r['paid'],uncertain=r['unknown'],proposed=first)
def stress_cases(a):
    rows={}
    cases={'avoid':('Please avoid green.','green'),'choice':('No green or blue.','green'),
           'only':('No green, only blue.','green'),'please':('No, green please.','green'),
           'avoid-mixed':('I did not say avoid green.','green'),'lead':('No, green or blue.','green'),
           'two-changes':('No green. Actually green.','green'),'mixed':('No green if possible.','green'),
           'condition':('No green unless it is on sale.','green'),'free':('No preference.','preference'),
           'optional':('No green or blue if available.','green'),'point':('No green like the jacket.','green')}
    for name,(reply,parsed) in cases.items():rows[name]=contacts15.hear(a,name,reply,parsed)
    return rows
def more(arms):
    data={}
    for arm in arms:
        a=ex.load(variant(arm))
        tags='matching folded missing nested compound ambiguous untyped unrelated negative multiple other absent initial dropped conflict'.split()
        data[arm]=dict(seller={tag:seller(a,tag) for tag in tags},reply=stress_cases(a))
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1] in ('edges','panel','shapes','contexts','hard','more'):
        name=sys.argv[1]
        data=more(sys.argv[2:]) if name=='more' else review(name,sys.argv[2:])
        write('decision-'+name+'.json.xz',data)
    else:
        for arg in sys.argv[1:]:
            name,arm=arg.split('/')
            write(arm+'-'+name+'.json.xz',collect(name,arm))
            print(name,arm,'done',flush=True)
