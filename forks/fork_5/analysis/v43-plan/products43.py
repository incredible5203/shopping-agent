"""Follow the first reply through an actual cart. Recompute the cheapest eligible item using only stored requirements."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial43 import *
FAMILIES=[('apron','fabric','denim','canvas'),('stool','finish','pale oak','walnut'),
          ('headset','connection','usb3','usb2'),('projector','resolution','1080p','720p')]
def designs():
    for i,flip,mode,form in itertools.product(range(4),range(2),('empty','crowd','correct','other'),range(4)):
        yield 'core',i,flip,mode,form,'direct',30,4
    for i,flip,mode,form in itertools.product((0,3),range(2),('empty','crowd','correct'),(0,2)):
        yield 'two needs',i,flip,mode,form,'preference',30,4
    for i,flip,mode,form in itertools.product((0,2),range(2),('empty','crowd'),(0,1)):
        yield 'second',i,flip,mode,form,'direct',30,4
    for i,flip,style in itertools.product((0,3),range(2),('negative','other wish','approval','priority','vendor','correction','two','no contact')):
        yield 'scope',i,flip,'empty',0,style,30,4
    for flip,mode,steps,latency in itertools.product(range(2),('empty','crowd'),(10,12,14,16,19,23,30),(4,15,27)):
        yield 'pressure',1,flip,mode,0,'direct',steps,latency
    for i,flip,mode in itertools.product(range(4),range(2),('empty','crowd')):
        yield 'already correct',i,flip,mode,1,'direct',30,4

def response(field,v,form):
    return [f'My {field} has to be {v}, please.',f'For the {field}, I require {v}.',
            f'Please set the {field} to {v}.',f'I need my {field} to be {v}.'][form]
def run(m,case):
    panel,i,flip,mode,form,style,steps,latency=case
    noun,f,good,bad=FAMILIES[i]
    sentence=response(f,good,form)
    blue='The color must be blue.'
    original=t.h.run_one
    log=[]
    def wrapped(*args,**kwargs):
        edit=kwargs['edit']
        def modify(s):
            edit(s)
            sh=s['shopper']
            sh['hidden_needs'][0]['reply']=sentence
            items=s['catalog']
            if panel=='two needs':
                # The shopper answers the explicit field in a list and reveals blue only if actually asked on its own.
                sh['hidden_needs'].append(dict(id='color',keywords=['color'],reply=blue))
                sh['replies']['one_at_a_time']=[sentence]
                s['requirements']['lines'][0]['conditions'].append(dict(attr='color',op='eq',value='blue',source='shopper'))
                items[0]['attributes'][f]=good
                items[2]['attributes'][f]=bad
            if panel=='already correct':
                items[0]['attributes'][f]=good
                items[2]['attributes'][f]=bad
            wanted=[z for z in items if z['in_stock'] and z['attributes']['condition']=='new' and z['attributes'][f]==good and
                    (panel!='two needs' or z['attributes']['color']=='blue')]
            pick=min(wanted,key=lambda r:r['price'])
            assert pick==items[int(panel!='already correct')]
            s['acceptable_finals']=[dict(decision='order',lines=[dict(id=pick['id'],units=1)])]
            if i%2:items.reverse()
        class Read(kwargs['stub_class']):
            def hear(self,p,n):
                tail=p.split('QUESTIONS AND ANSWERS:')[-1]
                if not n and mode=='crowd':return '{"crowded":[1]}'
                if not n and mode=='other':return json.dumps(dict(needs=[dict(item=1,need='color: red')]))
                if mode=='empty' and (not n or panel=='second'):return '{}'
                if blue in tail:return json.dumps(dict(needs=[dict(item=1,need='color: blue')]))
                if sentence in tail:return json.dumps(dict(needs=[dict(item=1,need=f+': '+good)]))
                return super().hear(p,n)
        kwargs.update(edit=modify,stub_class=Read)
        z=original(*args,**kwargs)
        log.extend([e['tool'],e['args']] for e in z['log'])
        return z
    with patch.object(t,'FAMILIES',FAMILIES),patch.object(t.h,'run_one',wrapped):
        x=reader.run(m,(panel,i,style,flip,'plain' if panel=='second' else 'tolerant',0,'good',steps,latency))
    if x['grade']:assert x['amount']==(1200 if panel=='already correct' else 2200)
    assert x['micro']<=48855 and x['actions']==sha(json.dumps(log,sort_keys=True).encode())[:20]
    return dict(x,mode=mode,form=form,tools=log)
def group(a):
    m=store.load(a)
    out=[run(m,case) for case in designs()]
    print(a,len(out),Counter((r['panel'],r['grade']) for r in out),flush=True)
    return out
def order(a):
    ids=[2,18,56,95,118,129,132,147,155,169,186,228,284,296]
    tests=list(designs())
    ctrl={i:run(store.load(a),tests[i]) for i in ids}
    m=store.load(a)
    seq={'forward':ids,'reverse':ids[::-1],'interleave':ids[::2]+ids[1::2],'repeated':ids[3:7]*4+ids}
    for path in seq.values():
        for i in path:assert run(m,tests[i])==ctrl[i],(a,i)
    return seq
if __name__=='__main__':
    t,reader,store=setup(Path(sys.argv[1]))
    labels=sys.argv[2:] or ARMS
    with ProcessPoolExecutor(5) as pool:
        out=dict(zip(labels,pool.map(group,labels)))
        write('products.json.xz',out)
        if labels==ARMS:
            keys=('B','Q','TRV','PRV','TRVJ')
            write('visits.json',dict(zip(keys,pool.map(order,keys))))
