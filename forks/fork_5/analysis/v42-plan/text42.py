"""Separate direct reply recognition, observed ordering and unknown live applicability."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import answers41 as first,field41 as field
def observe(directory):
    _,_,store=setup(directory)
    mods={a:store.load(a) for a in ('B','G','W','GW')}
    @lru_cache(None)
    def split(a,text):return int(first.send(mods[a],text)['status']=='crowded')
    # Evaluate only the shape expression from our candidate. No archived code is loaded.
    body=ast.parse(trial('G'))
    method=next(x for x in ast.walk(body) if isinstance(x,ast.FunctionDef) and x.name=='hear_answer')
    assignments=[x for x in ast.walk(method) if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name)
                 and x.targets[0].id in ('part','hit') and (isinstance(x.value,ast.Constant) or isinstance(x.value,ast.Call) and getattr(x.value.func,'attr','')=='fullmatch')]
    assert len(assignments)==2
    gate=compile(ast.Module(body=assignments,type_ignores=[]),'<shape>','exec')
    def shape(topic,words):
        scope=dict(re=re,key=re.escape(topic),words=words.strip())
        exec(gate,scope)
        return int(bool(scope['hit']))
    assert shape('cover','For the cover, I need soft suede.') and not shape('cover','No, anything except suede.')
    out=[]
    for n in (57,58,59):
        for pos,ep in enumerate(field.prior.feed(n)):
            w=ep['family']
            events=[]
            for e in ep['interaction']:
                if not e.get('shopper_message'):continue
                answer=e['shopper_message'].strip()
                label=field.prior.labels[n,w[:5],answer]
                kind,topics=field.prior.form(e['message'])
                previous=events[-1] if events else None
                related=kind=='plain' and previous and previous[0]=='one_at_a_time' and previous[1]=='listed' and previous[2][0]==topics[0]
                out.append(dict(race=n,world=w,episode=pos,step=e['step_index'],category=label,digest=sha(answer.encode())[:20],
                    form=kind,after=int(bool(related)),shape=shape(topics[0],answer) if kind=='plain' else 0,
                    **{a:split(a,answer) for a in mods}))
                events.append((label,kind,topics))
    assert len(out)==2998
    for x,y in zip(out,rows('../v41-plan/vocabulary.csv')):
        assert all(str(x[k])==y[k] for k in ('race','world','episode','step','category','digest'))
        assert x['B']==int(y['Y']=='crowded')
    return out
def phrases(directory):
    _,_,store=setup(directory)
    mods={a:store.load(a) for a in ('B','G','W','GW')}
    data=[]
    for lead,body,tail in itertools.product(('Please ','Could you ','Just ',''),('ask me one question per turn','ask me a single question per message','take those separately for me','one topic per message','one query at a time'),('',' Help me with both.',' Do not ask again.',' Ask for approval before paying.',' Ask about the last one instead.')):
        txt=lead+body+'.'+tail
        data.append(('single' if not tail else 'added',int(not tail),txt))
    for before,body in itertools.product(('He said, ','Does this mean ','Never ','If convenient, ','The supplier asked, ','Order these one by one. '),
            ('Ask me a single question per turn.', 'One query per message.', 'Take those separately for me.')):
        data.append(('scope',0,before+body))
    for noun in ('packages','bills','refunds','orders','payments','items','transfers'):
        for template in ('Could you take the {} separately for me?', 'One {} per message.', 'Please ask me about the {} separately.'):
            data.append(('other',0,template.format(noun)))
    return [dict(group=g,positive=p,text=x,**{a:int(first.send(m,x)['status']=='crowded') for a,m in mods.items()}) for g,p,x in data]
if __name__=='__main__':
    directory=Path(sys.argv[1])
    out=observe(directory)
    write('public.csv',table(out))
    data=phrases(directory)
    write('cues.csv',table(data))
    print(Counter((r['category'],r['after'],r['shape']) for r in out))
    print(Counter((r['positive'],r['B'],r['GW']) for r in data))
