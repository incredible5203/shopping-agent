"""Fresh product families, independently selected catalog rows and scripted reader faults."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
FAMILIES=[('journal','cover','soft suede','linen'),('kettle','finish','matte','glossy'),
          ('cushion','pattern','chevron','floral'),('basket','handle style','braided','smooth')]
CUES=['One question at a time.','Could you take those separately for me?','Ask me a single question per message.',
      'Please ask those separately.', 'One question per turn.','Please split them up.',
      'Ask the other one first.','Please ask one question at a time. I need approval first.']
def designs():
    for i,style,flip,cue,mode in itertools.product(range(4),('direct','preference'),range(2),range(5),('blank','parsed first','parsed second','normal')):
        yield 'core',i,style,flip,cue,mode,30,4
    for i,style,cue in itertools.product((0,3),('direct','negative','correction','priority','approval','other wish','no contact','vendor','two'),(0,1,5,6,7)):
        yield 'scope',i,style,0,cue,'blank',30,4
    for cue,mode,steps,latency in itertools.product((0,1),('blank','parsed first'),(10,15,19,23,30),(4,15)):
        yield 'pressure',2,'direct',0,cue,mode,steps,latency
    for i,cue,mode in itertools.product(range(4),(0,1),('negated','revised','extra','reference','bare','conflict','unavailable','other value','case','conditional','replace')):
        yield 'answer',i,'direct',0,cue,mode,30,4

def run(m,case):
    panel,i,style,flip,cue,mode,steps,latency=case
    noun,f,good,bad=FAMILIES[i]
    sentence=[f'For the {f}, I need {good}.',f'My {f} must be {good}!',f'I need {good} for my {f}.',f'The {f} has to be {good}, please.'][i]
    # The affirmative target is unchanged when the shopper also rejects a distractor.
    sentence={'negated':f'Not {bad}, please.','revised':f'{bad}? Actually make that {good}.','extra':sentence+' No rush.',
        'reference':'I mean the second one.','bare':good,'unavailable':f'I need silver for my {f}.',
        'other value':f'My {f} must be {bad}.','case':sentence.replace(good,good.upper()),
        'conditional':f'If available, I need {good} for the {f}.','replace':f'My {f} must be {good} instead.'}.get(mode,sentence)
    real=t.h.run_one
    def wrapped(*args,**kw):
        base=kw['edit']
        def edit(s):
            base(s)
            sh=s['shopper']
            sh['replies']['one_at_a_time']=[CUES[cue]]
            sh['hidden_needs'][0]['reply']=sentence
            if mode=='other value':
                s['catalog'][0]['attributes'][f],s['catalog'][1]['attributes'][f]=good,bad
                next(x for x in s['requirements']['lines'][0]['conditions'] if x['source']=='shopper')['value']=bad
            if i%2:s['catalog'].reverse()
            assert len(s['catalog'])==4
        class Parser(kw['stub_class']):
            def hear(self,p,n):
                if mode=='normal' or mode=='parsed second' and n or mode=='parsed first' and not n:return super().hear(p,n)
                if n and mode=='conflict':return json.dumps(dict(needs=[dict(item=1,need=f+': '+bad)]))
                return '{}'
        kw.update(edit=edit,stub_class=Parser)
        return real(*args,**kw)
    with patch.object(t,'FAMILIES',FAMILIES),patch.object(t.h,'run_one',wrapped):
        r=reader.run(m,(panel,i,style,flip,'plain',0,'good',steps,latency))
    r.update(cue=cue,fault=mode,score=int(panel!='answer'))
    assert r['micro']<=48855 and r['end'] in ('open','order','decline')
    return r
def group(a):
    m=store.load(a)
    rs=list(designs())
    out=[run(m,case) for case in rs]
    print(a,len(out),Counter((r['panel'],r['grade'],r['contacts']) for r in out),flush=True)
    return out
def order(a):
    cases=list(designs())
    ids=[0,5,49,85,154,219,269,323,390,425,460,475,507]
    ref={i:run(store.load(a),cases[i]) for i in ids}
    m=store.load(a)
    results={}
    for k,seq in dict(grouped=ids,reverse=ids[::-1],mixed=ids[::2]+ids[1::2],repeat=ids[5:7]*6+ids).items():
        for i in seq:assert run(m,cases[i])==ref[i],(a,k,i)
        results[k]=seq
    return results
if __name__=='__main__':
    t,reader,store=setup(Path(sys.argv[1]))
    if '--smoke' in sys.argv:
        for a in ('B','G','GW'):
            m=store.load(a)
            for i in (0,1,4,19,80,160,240,380,450,453):
                r=run(m,list(designs())[i])
                print(a,i,r['grade'],r['answer2'],[e['active'] for e in r['events'] if 'active' in e],flush=True)
        sys.exit(0)
    with ProcessPoolExecutor(5) as pool:
        write('fresh.json.xz',dict(zip(ARMS,pool.map(group,ARMS))))
        write('order.json',dict(zip(('B','G','GW'),pool.map(order,('B','G','GW')))))
