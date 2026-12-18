"""Final counterfactual. Keep explicit exclusions negative and respect withdrawn terms."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import decision16
from decision16 import *

FINAL='YVPT'
first=decision16.variant
def variant(arm):
    code=first(arm.replace('Z','Y').replace('T','S'))
    if 'Z' in arm:
        m="entry['need'] = key + ': ' + reply.lower().removeprefix('please ')"
        assert code.count(m)==1
        code=code.replace(m,"entry['need'] = key + ': ' + re.sub(r'^(?:please )?avoid ', 'no ', reply.lower())")
    if 'T' in arm:
        m='                    field,sep,asked = str(requirement).partition(\':\')'
        assert code.count(m)==1
        code=code.replace(m,"                    if requirement in matched[0].dropped:\n                        continue\n"+m)
        m='                    for k,v in row.items():\n                        if (_words(k) == _words(field) and isinstance(v,str) and re.fullmatch(r\'[A-Za-z]+\',v)\n                                and v.casefold() != asked.strip().casefold()):\n                            conflict = True'
        assert code.count(m)==1
        code=code.replace(m,"                    for record in (row, _fact_block(row) or {}):\n"+'\n'.join('    '+s for s in m.replace('row.items()','record.items()').splitlines()))
    if 'V' in arm:
        m="            barred = {'not', 'no', 'least', 'most', 'under', 'over', 'unlike',"
        assert code.count(m)==1
        code=code.replace(m,m.replace("'no',","'no', 'avoid',"))
    assert len(code.encode())<900000
    return code

def collect(name,arm):
    with patch.object(trial16,'variant',variant):return trial16.collect(name,arm)

def extra(code):
    a=ex.load(code)
    cases={'avoid-both':('Avoid amber or grey.','amber','grey','amber',[]),
           'avoid-reverse':('Please avoid grey or amber.','grey','amber','grey',[]),
           'deny-choice':('No amber, only grey.','amber','grey','amber',[2]),
           'dark':('Dark amber.','amber','dark amber','amber',[2]),
           'preference':('No preference.','matte','grey','preference',[1,2]),
           'positive':('Dark amber.','amber','dark amber','dark amber',[2]),
           'negative':('Avoid amber.','amber','amber','amber',[]),
           'late':('No amber.','grey','amber','amber',[1]),
           'possible':('Amber or grey.','amber','grey','amber or grey',[1,2]),
           'correct-negative':('Avoid amber or grey.','amber','grey','avoid amber or grey',[])}
    data={}
    for tag,(text,x,y,parsed,eligible) in cases.items():
        with patch.dict(orders15.CASES,{'injected':(text,x,y,eligible)}):
            for brand in ('Q','Sample'):
                data[brand+'/'+tag]=study16.episode(a,'injected',True,brand,'full',parsed)
    return normalize(data)
def review(name,arms):
    if name=='extra':return {arm:extra(variant(arm)) for arm in arms}
    with patch.object(decision16,'variant',variant):
        if name=='more':return decision16.more(arms)
        return decision16.review(name,arms)
if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1] in ('edges','panel','shapes','contexts','hard','more','extra'):
        name=sys.argv[1]
        write('final-'+name+'.json.xz',review(name,sys.argv[2:]))
    else:
        for arg in sys.argv[1:]:
            name,arm=arg.split('/')
            write(arm+'-'+name+'.json.xz',collect(name,arm))
            print(name,arm,'done',flush=True)
