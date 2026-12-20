"""Isolate the transition after HEAR. Scripted facts are explicit assumptions, not predictions."""
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from store import *
m=load('B')
def state():
    o=m.Loom.__new__(m.Loom)
    m.Interview._state(o)
    o.items=[SimpleNamespace(name=name,shelf=name,musts=[],told=[],free=[],dropped=[]) for name in ('coat','boots')]
    o.full={}
    o.key_table=lambda:[('',x,1,[]) for x in ('color','material','screen type','type','size','length','waist','position','pack type')]
    o.title_key=lambda:None
    o.refs=[]
    o.lanes={1:['color','material','type'],2:['color','length']}
    o.trace=[]
    o.limits=m._Limits()
    return o
def step(o,labels,words,needs=(),crowded=False,free=False,item=1):
    label=labels[0]
    payload=dict(needs=[dict(item=n,need=t) for n,t in needs],crowded=[1] if crowded else [],free=[dict(item=item,property=label)] if free else [])
    o.hear=lambda batch,size:payload
    question='What '+' or '.join(labels)+' would you like for the '+o.items[item-1].name+'?'
    o.hear_answer(item,labels,False,[(item,question,words)],[])
def run():
    rows=[]
    # Distinguish whether the question is taken out of rotation and whether it was answered.
    for name,q,a,reply,intent in [
        ('direct','color','Black, please.',[(1,'color: black')],'settled'),
        ('same words','color','I still need black.',[(1,'color: black')],'settled'),
        ('different spelling','color','Only black for me.',[(1,'Color: BLACK')],'settled'),
        ('new need','color','Make it red instead.',[(1,'color: red')],'revision'),
        ('negation','color','Not black after all.',[(1,'color: not black')],'revision'),
        ('same owner other field','material','Still black please.',[(1,'color: black')],'open'),
        ('same owner restated','material','Only black for me.',[(1,'Color: BLACK')],'open'),
        ('other owner','material','The boots need leather.',[(2,'material: leather')],'open'),
        ('related field','type','The pack type has to be box.',[(1,'pack type: box')],'open'),
        ('no preference','material','Leave that wide open.',[],'free'),
        ('acknowledgement','material','I see, thank you.',[],'open'),
        ('confusion','material','Could you say that more simply?',[],'open'),
        ('single request','material|size','Just one question at a time.',[],'single'),
        ('unparsed request','material|size','First things first, one please.',[],'single'),
        ('one of two','material|size','I want a large size.',[(1,'size: large')],'partial'),
        ('off topic','material|size','The boots must be white.',[(2,'color: white')],'open')]:
        o=state()
        if name!='direct':step(o,['color'],'Black',[(1,'color: black')])
        labels=q.split('|')
        step(o,labels,a,reply,crowded=name=='single request',free=intent=='free')
        done=[k for k in labels if (1,m._words(k)) in o.done_labels]
        rows.append(dict(case=name,asked=q,answer=a,injected=str(reply),expected=intent,kind=o.reply_kind,retired='|'.join(done),
                         first_told=o.told_about(1,labels[0]),follow_up=str(o.follow_up),item1=str(o.items[0].told),item2=str(o.items[1].told),free=str(o.items[0].free)))
    write('settlement.csv',rows)
    # Independent equivalence oracle. A merge decision alone cannot resolve revisions or prove eligibility.
    tests=[
        ('memory technology','DDR2','ddr2',True),('length','at least 2 m','2 m or more',True),
        ('length','at most 2 m','no more than 2 m',True),('length','2 m','200 cm',True),
        ('length','at most 2 m','at least 2 m',False),('length','2 m','2 mm',False),
        ('memory technology','DDR2','not DDR2',False),('connector','USB C to USB C','USB A to USB C',False),
        ('connector','USB C to USB A','USB A to USB C',False),('size','M','m',False),
        ('pack size','6 packs','6 pieces',False),('color','black','black or blue',False),
        ('position','upper','lower',False),('capacity','2 GB','2 GiB',False),
        ('level','5','at least 5',False),('fit','compatible with X','same as X',False),
        ('size','same as X','different from X',False),('size','same as X','same as Y',False)]
    def controlled(k,s):
        if k=='length':
            match=re.fullmatch(r'(?:(at least|at most|no more than) )?(\d+) (cm|m|mm)( or more)?',s)
            if match:
                op='min' if match[4] or match[1]=='at least' else 'max' if match[1] else 'eq'
                return op,int(match[2])*dict(m=1000,cm=10,mm=1)[match[3]]
        if k=='memory technology' and re.fullmatch('ddr[0-9]',s.lower()):return s.lower()
        return s
    def similar(x,y):
        a,b=map(lambda s:set(s.casefold().split()),(x,y))
        return a<=b or b<=a
    rows=[dict(field=k,before=x,after=y,same=int(eq),literal=int(x==y),words=int(similar(x,y)),typed=int(controlled(k,x)==controlled(k,y))) for k,x,y,eq in tests]
    write('equivalence.csv',rows)
    print({k:Counter((r['same'],r[k]) for r in rows) for k in ('literal','words','typed')})
if __name__=='__main__':run()
