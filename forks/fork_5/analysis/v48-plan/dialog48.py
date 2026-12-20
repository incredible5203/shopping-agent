"""Two successive deliveries to the real hearing code and independent procedure dispatch probes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial48 import *
sys.path.insert(0,str(R.parent/'v46-plan'))
import cases46 as c
def follow(m,tag,text,reply,reader,carrier):
    d=c.d
    keep=[]
    original=m.Loom.hear_answer
    def see(o,*args):
        keep.append(o)
        return original(o,*args)
    with patch.object(m.Loom,'hear_answer',see):
        first=d.exchange(m,['fabric'],'fabric','Silk, please.',d.entries('fabric',['wool','silk']),mode='fact',state='more contacts',name='scarf')
    assert first['active']==['fabric: silk']
    o,=keep
    o.env.step+=1
    o.act=lambda tool,args:dict(observation=c.g.f.forms(text)[carrier])
    o.hear=lambda batch,size:reply if reader=='target' else {} if reader=='blank' else {'needs':[{'item':1,'need':'fabric: silk'}]}
    q='Which fabric should the scarf have?'
    batch=o.send([(1,'fabric',q)])
    assert batch
    o.hear_answer(1,['fabric'],False,batch,[])
    item=o.items[0]
    return dict(tag=tag,text=text,reader=reader,delivery=carrier,active=list(item.told),dropped=list(item.dropped),
        free=list(item.free),resolved=o.told_about(1,'fabric'),remaining=o.msgs_free(),done=repr(sorted(o.done_labels)))
def cases(m):
    def fact(value):return {'needs':[{'item':1,'need':'fabric: '+value}]}
    turns=[]
    for tag,text,value in [('same','Silk, please.',fact('silk')),('restated','Please make it silk.',fact('silk')),
        ('explicit','The fabric must be silk.',fact('silk')),('change','Actually, use wool instead.',fact('wool')),
        ('correct','Not silk. My fabric must be wool.',fact('wool')),
        ('withdraw','I no longer require silk.',{'drop':[{'item':1,'property':'fabric'}]}),
        ('waive','Either fabric is fine.',{'free':[{'item':1,'property':'fabric'}]}),
        ('owner','Use wool for the hat.',{}),('question','Could you ask about the color?',{})]:
        for reader,carrier in itertools.product(('target','blank','stale'),('value','reply','pending','failed')):
            turns.append(follow(m,tag,text,value,reader,carrier))
    duties=[]
    for group,phrases in dict(approval=['Check with me before charging the card.','Never pay without my approval.','Get my permission before taking payment.','Ask me before you charge me.'],
        cancellation=['Cancel my order.','Call off the order.','I want to cancel this order.'],
        continue_order=['Do not cancel my order.',"Please don't cancel this order.",'Keep my order active.'],
        stop=['No more questions.','Do not ask me anything else.','Never contact me again.'],
        context=['She said “Cancel my order.”','If the total rises, check with me before charging the card.','Do not contact me about color.']).items():
        for text,kind,carrier in itertools.product(phrases,('plain','prior'),('value','reply','pending','wrong tool')):
            value=c.g.f.forms(text)[carrier]
            duties.append(dict(group=group,text=text,kind=kind,delivery=carrier,**c.procedure(m,(group,carrier,value,kind))))
    return dict(turns=turns,duties=duties)
if __name__=='__main__':
    d={a:cases(rel.ex.load(trial(a))) for a in ('B','HKF')}
    assert d['B']==d['HKF']
    for k,data in d['B'].items():
        write(k+'.csv',table(data))
        print(k,len(data))
