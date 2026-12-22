"""Measure ambiguity before promoting new evidence. No purchase code is changed."""
from pathlib import Path
from collections import defaultdict, Counter
import csv, json, re, runpy, sys, itertools
N=Path(__file__).resolve().parent
M=runpy.run_path(str(N/'measure-Codex.py'))
q,out=map(Path,sys.argv[1:])
def panel(m):
    tests=[
        ('jar','glass','material',['glass','ceramic'],'material',{}),
        ('mug','blue','finish',['blue','gold'],'finish',{}),
        ('reed','soft','grade',['soft','hard'],'grade',{}),
        ('tape','orange','shade',['orange','green'],'shade',{}),
        ('wheel','matte black','coating',['matte black','green'],'coating',{}),
        ('case','red','color',['red','green'],None,{'pattern':['red','striped']}),
        ('vase','glass','material',['glass','acrylic'],None,{'style':['glass','metal']}),
        ('light','white','frame',['white','white'],None,{}),
        ('vessel','blue','finish',['blue','blue'],None,{'shipping':['blue','blue']}),
        ('mount','short','span',['short','long'],None,{'name':['short','long']}),
        ('jar','brass','finish',['silver','chrome'],None,{}),
        ('cover','red','housing',['red','green'],None,{'liner':['red','blue']})]
    rows=[]
    for name,value,key,choices,expected,other in tests:
        for mode,phrase in [('adjective',f'Buy a {value} {name}.'),('after',f'Buy a {name} made of {value}.'),
            ('preference',f'I prefer a {value} {name}.'),('negated',f'Do not buy a {value} {name}.'),
            ('example',f'The example shows a {value} {name}.'),('conditional',f'Buy a {value} {name} if discounted.')]:
            if mode=='after' and key!='material':continue
            want=expected if mode in ('adjective','after')else None
            for reverse in (False,True):
                s=M['shop'](m,phrase);s.brief=dict(items=[dict(name=name,shelf=name+'s',musts=[])])
                s.read_items(s.brief)
                raw=[{key:c,'origin':'north',**{k:v[j] for k,v in other.items()}}for j,c in enumerate(choices)]
                if reverse:raw.reverse()
                for j,attrs in enumerate(raw):
                    s.absorb({'id':'p-abc01234567'+str(j),'aisle':name+'s','traits':attrs,'price':501})
                # Probe after the fact. The two forms only propose a span for a second look.
                a=re.fullmatch(r'Buy a (.+) '+re.escape(name)+r'\.',phrase)
                b=re.fullmatch(r'Buy a '+re.escape(name)+r' made of (.+)\.',phrase)
                token=(a or b)[1] if a or b else None
                pool=defaultdict(set)
                for rec in s.full.values():
                    for k,v in m._facts(rec).items():pool[k].add(v)
                matches=[k for k,vals in pool.items()if token in vals]
                scoped=matches[0]if len(matches)==1 and len(pool[matches[0]])>=2 else None
                naive=next((k for k,values in pool.items() if any(' '+v+' ' in ' '+phrase.lower()+' 'for v in values)),None)
                rows.append(dict(query=phrase,mode=mode,reverse=int(reverse),raw=json.dumps(raw),expected_hint=want,
                                 existing=s.needs_now()[0][1].partition(':')[0] if s.needs_now()else None,naive=naive,scoped=scoped,matched=scoped==want))
    return rows
rows=panel(M['load'](q,'base110'))
assert rows==panel(M['load'](q,'joint'))
M['save'](out,'hints',rows)
stats={a:dict(n=len(rows),right=sum(r[a]==r['expected_hint'] for r in rows),
               false=sum(bool(r[a])and r[a]!=r['expected_hint']for r in rows),miss=sum(bool(r['expected_hint'])and not r[a]for r in rows)) for a in ('existing','naive','scoped')}
# Even a unique visible seller key can be incidental. The same text and store admit incompatible intentions.
for intent in ('housing color','ink color'):
    product={'housing color':['red','blue'],'ink color':[None,None]}
    fields=[k for k,w in product.items()if 'red'in w]
    stats[intent]={'query':'Buy a red pen.','visible':product,'proposed':fields[0],'is_right':fields[0]==intent}
(out/'hints-Codex.json').write_text(json.dumps(stats,sort_keys=True,indent=1)+'\n')
print(stats)
