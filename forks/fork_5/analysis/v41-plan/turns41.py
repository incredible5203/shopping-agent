"""Two-contact scenarios with fixed plans and independently regenerated replies."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
FAMILIES=[('lamp','shade','linen','cotton'),('backpack','closure','zipper','buckle'),
          ('travel case','handle type','telescopic','fixed'),('notebook','binding','spiral','glued'),
          ('rug','edge style','tassels','plain'),('flask','lid','sliding','twist')]
def designs():
    # Keep both planner orders. Vary first response separately from the hidden fact.
    for i,style,flip,reply,phrase in itertools.product(range(3),('direct','preference','indirect'),(0,1),('first','plain','polite','named','tolerant'),(0,1)):
        yield 'core',i,style,flip,reply,phrase,'good',30,4
    for i,style,flip,reply in itertools.product((0,2),('two','alias','negative','correction','priority','vendor','unknown','no contact','approval','other wish'),(0,1),('first','plain','tolerant')):
        yield 'scope',i,style,flip,reply,0,'good',30,4
    for i,flip,reply,read in itertools.product((1,3),(0,1),('plain','polite','different','named','first','tolerant'),('empty first','empty all','wrong crowd')):
        yield 'reader',i,'direct',flip,reply,1,read,30,4
    for i,flip,reply in itertools.product((0,2,3),(0,1),('color','ordinal','last','negated','retract','another','first','topic','mixed')):
        yield 'direction',i,'direct',flip,reply,0,'good',30,4
    for flip,steps,latency in itertools.product((0,1),(10,15,19,30),(4,15)):
        yield 'limits',3,'preference',flip,'first',0,'good',steps,latency
    for flip,reply,style in itertools.product((0,1),('first','plain','named','tolerant'),('direct','preference','unknown')):
        yield 'other need',3,style,flip,reply,1,'good',30,4

    for i,flip,reply,phrase in itertools.product((4,5),(0,1),('plain','polite','different','first','sequence','separate','split','tolerant'),(0,1)):
        yield 'transfer',i,'preference',flip,reply,phrase,'empty first',30,4
    for flip,steps,latency in itertools.product((0,1),(10,15,19,23,30),(4,15)):
        yield 'missing under pressure',3,'preference',flip,'polite',0,'empty first',steps,latency
    for i,flip,reply,read in itertools.product((0,2,5),(0,1),('divide','first now','only','package','value','retract','another','topic'),('empty first','good')):
        yield 'new replies',i,'direct',flip,reply,i%2,read,30,4
    for i,flip,style in itertools.product((0,4),(0,1),('no contact','approval','priority','other wish','negative','correction')):
        yield 'duty reader',i,style,flip,'plain',1,'empty first',30,4

def wording(f,style):
    d=f'Ask me about my {f} before ordering.'
    p=f'Please check my {f} preference with me.'
    return {
        'direct':d,'preference':p,'indirect':f'Find out which {f} I need, so ask me first.',
        'two':f'Ask me about color and {f}.',
        'alias':'Ask me about color. I need you to get my choice of finish.',
        'negative':f'Do not ask me about {f}.',
        'correction':d+' I meant color instead.',
        'priority':p+' Ask me about color first.',
        'vendor':p.replace('with me','with the seller'),
        'unknown':'Find out what I prefer.',
        'no contact':d+' Do not contact me.',
        'approval':p+' You must have my approval before paying.',
        'other wish':d+' I want a reply about hue.'}[style]

def responses(f):
    return {'first':'One question at a time, please. Ask me the first one on its own.',
            'plain':'One question at a time.',
            'polite':'Just one thing at a time, please.',
            'divide':"Can you split those up, I’d rather answer them separately?",
            'first now':'Could you take the questions in turn, just the first one for now?',
            'only':'Please split your questions up.',
            'package':'Please split them up.',
            'value':f'One question at a time. No preference on {f}.',
            'sequence':'Could we take the questions in turn?',
            'separate':'Please ask those separately.',
            'split':'Split them up for me, please.',
            'different':'Could you take those separately for me?',
            'named':f'Ask me about my {f} first.',
            'color':'Please ask me about color first.',
            'ordinal':'One question at a time. Ask me the second one first.',
            'last':'Please ask me the last one on its own.',
            'negated':'Do not ask me the second one.',
            'retract':'Never mind. Do not send any more questions.',
            'another':'Ask me about the other item first.',
            'topic':f'One thing at a time. Please ask me about {f} first.',
            'mixed':f'Ask me about {f} first, but I also need a price.',
            'tolerant':'One topic at a time.'}

def scenario(m,case):
    panel,i,style,flip,reply,phrase,reader,steps,latency=case
    prod=FAMILIES[i]
    noun,f,good,bad=prod
    text=wording(f,style)
    message=responses(f)[reply]
    def run(mod,sid,**kw):
        def edit(s):
            kw['edit'](s)
            s['message_budget']=2
            s['max_steps']=steps
            s['query']=s['query'].replace('30 steps and at most one message',f'{steps} steps and at most two messages')
            d=wording(f,'direct')
            assert s['query'].count(d)==1
            s['query']=s['query'].replace(d,text)
            sh=s['shopper']
            sh['replies']['one_at_a_time']=[message]
            if panel=='other need':
                # The shopper may have no preference on the named topic but a separate color need.
                sh['hidden_needs']=[dict(id='color',keywords=['color'],reply='The color has to be blue.')]
                sh['open_topics']={} if reply=='tolerant' else {f:[f]}
                c=next(x for x in s['requirements']['lines'][0]['conditions'] if x['source']=='shopper')
                c.update(attr='color',value='blue')
                assert s['catalog'][1]['attributes']['color']=='blue' and s['catalog'][0]['attributes']['color']!='blue'
        seen=[]
        class Planner(kw['stub_class']):
            def answer(self,body):
                kind,msg=super().answer(body)
                seen.append((kind,sha(json.dumps(body,sort_keys=True).encode())[:20]))
                return kind,msg
            def hear(self,p,n):
                if reader=='empty all' or reader=='empty first' and not n:return '{}'
                if reader=='wrong crowd' and n==0:return json.dumps(dict(needs=[],crowded=[1],free=[],drop=[],budget=None))
                return super().hear(p,n)
        events=[]
        def watch(k,func):
            def event(self,*args,**kw):
                result=func(self,*args,**kw)
                if k=='hear_answer':
                    events.append(dict(step=k,labels=list(args[1]),kind=self.reply_kind,split=repr(getattr(self,'split_reply',None)),active=list(self.items[0].told),
                        done=sorted(self.done_labels),queue=repr(self.follow_up),free=self.msgs_free()))
                if k in ('next_question','lane_pick') and result:events.append(dict(step=k,labels=list(result[1])))
                return result
            return event
        with contextlib.ExitStack() as context:
            for k in ('hear_answer','next_question','lane_pick'):
                context.enter_context(patch.object(mod.Loom,k,watch(k,getattr(mod.Loom,k))))
            z=h.run_one(sid,source=str(F/'agent_v40.py'),module=mod,stub_class=Planner,
                edit=edit,model_seconds=latency,keep=True)
        assert not z['crashes'] and z['steps']<=z['max_steps'] and z['messages']<=2
        q=[(next(iter(e['args'].values())),str(e['observation'])) for e in z['log'] if e['tool']=='ShopperMessage']
        assert len(q)==z['messages']
        end=z['final'] or {}
        question=lambda k:q[k][0] if k<len(q) else ''
        answer=lambda k:q[k][1] if k<len(q) else ''
        return dict(panel=panel,request=text,policy=reply,reader=reader,steps_allowed=steps,latency=latency,
            first=question(0),answer1=answer(0),second=question(1),answer2=answer(1),
            grade=z['grade'],observed=z['need_disclosed'],end=end.get('decision','open'),
            lines=json.dumps(end.get('lines',{}),sort_keys=True),amount=end.get('total',''),steps=z['steps'],
            contacts=z['messages'],calls=z['model_calls'],micro=round(z['stub_cost']*1e6),seconds=z['fake_seconds'],
            actions=sha(json.dumps([(e['tool'],e['args']) for e in z['log']],sort_keys=True).encode())[:20],
            models=seen,events=events)
    with patch.object(scope.products,'record',run):
        return dict(style=style,**scope.products.one(m,prod,0,phrase,flip,int(reply=='tolerant')))

def group(a):
    m=store.load(a)
    out=[scenario(m,k) for k in designs()]
    print(a,len(out),Counter((r['panel'],r['grade']) for r in out),flush=True)
    return out
if __name__=='__main__':
    assert __debug__
    scope,store=setup(Path(sys.argv[1]))
    h=scope.h
    labels=sys.argv[2:] or [a for a in ARMS if a!="Y"]
    d={}
    with ProcessPoolExecutor(4) as pool:
        jobs={pool.submit(group,a):a for a in labels}
        for fut in as_completed(jobs):
            k=jobs[fut]
            d[k]=fut.result()
    write('turns.json.xz' if 'B' in d else 'extra-turns.json.xz',d)
