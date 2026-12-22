"""Test customer contact allocation, item attribution, evidence shapes and cache revisions."""
from pathlib import Path
import csv, sys, json, runpy, re, lzma, itertools, types
from collections import Counter,defaultdict
N=Path(__file__).resolve().parent
M=runpy.run_path(str(N/'measure-Codex.py'))
load,shop,save,R=[M[k]for k in ('load','shop','save','R')]
def read(name):
    with open(R/(name+'.csv'),encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))

def simulate(m,policy,rule,turns,target,order,kit,shape,protected):
    # The mock customer answers the policy actually sent. No stored call is replayed.
    s=shop(m)
    s.roles={'ask':'chat'}
    text={'type':'string'}
    fields={'plain':{'text':text},'nested':{'payload':{'type':'object','properties':{'text':text}}},'tight':{'message':dict(text,maxLength=42)}}[shape]
    s.schemas={'chat':dict(type='object',properties=fields,required=list(fields))}
    s.msg_limit=turns+protected
    s.reserve=protected
    s.items=[m.Item('vial','vials',1,[])]
    lanes={1:list(order)}
    if kit:
        s.items.append(m.Item('sleeve','sleeves',1,[]))
        lanes[2]=['lining','thickness']
    s.set_lanes(lanes)
    if policy=='single':s.ask_mode='single'
    sent=[]; responses=[]
    def act(tool,args):
        q=next(iter(args.values()))
        if isinstance(q,dict):q=q['text']
        sent.append(q)
        s.env.step+=1
        labels=re.split(', | or ',q.split(' would')[0][5:])
        if len(labels)>1 and rule in ('split','unclear','missed'):
            rep='One topic per question, please.' if rule!='unclear' else 'Please put that more simply.'
        elif target in labels:rep=target+': amber'
        else:rep='Any is fine.'
        responses.append(rep)
        return {'observation':{'reply':rep}}
    def hear(batch,models,sizes):
        a=batch[0][2]
        if a.endswith(': amber'):return {'needs':[dict(item=batch[0][0],need=a)]}
        if a.startswith('One topic') and rule=='split':return dict(crowded=[1])
        if policy=='recover' and a in ('Please put that more simply.','One topic per question, please.'):return dict(crowded=[1])
        return {}
    s.act=act;s.hear=hear
    told=[]
    while s.msgs_free()>0 and s.left()>s.limits.question_keep:
        if not s.ask_next(told):break
    assert len(sent)==s.msg_used<=turns and s.step==s.msg_used and s.msg_limit-s.msg_used>=protected
    assert all(len(q)<=42 for q in sent) if shape=='tight' else True
    owner=2 if target=='lining'else 1
    return dict(ok=(owner,target+': amber')in s.needs_now(),contacts=len(sent),questions=sent,replies=responses,
                used={k:sorted(v)for k,v in s.lane_used.items()},remaining=s.msg_limit-s.msg_used)
def interviews(m):
    rows={}
    for rule,turns,rev,kit,shape,protected in itertools.product(('flexible','split','missed','unclear'),(1,2),(0,1),(0,1),('plain','nested','tight'),(0,1)):
        order=['color','seal'][::(-1 if rev else 1)]
        for target in ['color','seal']+(['lining']if kit else []):
            key=(rule,turns,rev,kit,shape,protected,target)
            rows[key]={p:simulate(m,p,rule,turns,target,order,kit,shape,protected)for p in ('baseline','single','recover')}
    return rows
def heard(m):
    data=[]
    for name,qitem,answer,item,need,valid in [
        ('direct',1,'I want blue.',1,'color: blue',True),
        ('different number',1,'I want 16 GB.',1,'capacity: 32 GB',False),
        ('wrong owner',1,'I want blue.',2,'color: blue',False),
        ('out of range',1,'I want blue.',99,'color: blue',False),
        ('negation',1,'I do not want blue.',1,'color: blue',False),
        ('different unit',1,'I want 32 MB.',1,'capacity: 32 GB',False),
        ('different relation',1,'At most 32 GB.',1,'capacity: at least 32 GB',False),
        ('same meaning',1,'I want 0.032 GB.',1,'capacity: 32 MB',True),
        ('wrong key',1,'Only blue, thanks.',1,'finish: blue',False),
        ('no delimiter',1,'Blue.',1,'green',False),
        ('multi item volunteered',1,'The sleeve needs blue.',2,'color: blue',True)]:
        s=shop(m);s.items=[m.Item('vial','vials',1,[]),m.Item('sleeve','sleeves',1,[])]
        q='What '+('capacity' if 'capacity:'in need else 'color')+' would you like for the vial?'
        a=s.grounded_needs([(qitem,q,answer)],{'needs':[dict(item=item,need=need)]})
        s.take_heard(a,[])
        # Compare a veto on assignments to any other item, even a named one.
        strict=bool(s.needs_now() and item==qitem)
        data.append(dict(case=name,question=q,reply=answer,item=item,proposal=need,valid=valid,admitted=bool(s.needs_now()),bound=s.needs_now(),same_owner=strict))
    return data
def typed(m):
    # Tables learned on another product under the same field path, local to this group.
    s=shop(m);s.items=[m.Item('dye','dyes',1,[])]
    details={'material':'glass','color':'amber'}
    first={'id':'p-012345678901','aisle':'dyes','price':100}
    records=[
      ('mapped',dict(facets=details),'amber'),('renamed',dict(blend=details),'amber'),
      ('singleton',dict(facets={'color':'amber'}),'amber'),
      ('sparse attribute',dict(facets={'color':'amber','size':None}),'amber'),
      ('sibling shipping',dict(shipping={'color':'amber'}),None),
      ('shipping bigger',dict(facets=details,shipping={'color':'pink','size':'large','material':'paper'}),'amber'),
      ('tie wrong first',dict(shipping={'color':'pink','size':'large'},facets=details),'amber'),
      ('tie right first',dict(facets=details,shipping={'color':'pink','size':'large'}),'amber'),
      ('scalar',dict(color='amber'),'amber'),
      ('pairs',dict(facets=[['color','amber'],['material','glass']]),'amber'),
      ('pair objects',dict(facets=[{'key':'color','value':'amber'},{'key':'material','value':'glass'}]),'amber'),
      ('pair reversed',dict(facets=[{'value':'amber','key':'color'},{'value':'glass','key':'material'}]),'amber'),
      ('pair conflict',dict(facets=[['color','pink'],['color','amber'],['material','glass']]),None),
      ('siblings',dict(variants=[dict(color='amber',size=1),dict(color='pink',size=2)]),None),
      ('conflict',dict(color='pink',facets=details),None),
      ('deeper',dict(facets={'traits':details}),'amber'),
      ('placeholder',dict(facets={'color':'unknown','material':'glass'}),None),
      ('unseen metadata',dict(context={'color':'amber','size':'large'}),None),
      ('future name',dict(weave={'colour':'amber','size':'large'}),'amber'),
      ('store changed',dict(facets={'color':'pink','weight':'300 g'},blend=details),'amber')]
    out=[]
    for name,part,expected in records:
        raw={**first,**part}
        rec=m._restore(raw)
        M['put'](s,rec)
        pairs=s.prop_pairs('i','color',True)
        got=pairs[0][1] if len(pairs)==1 else None
        def broad(v):
            if isinstance(v,dict):
                for k,r in v.items():
                    if k in ('colour','color'):return r
                    if (val:=broad(r)) is not None:return val
            if isinstance(v,list):
                for w in v:
                    if (val:=broad(w))is not None:return val
        # The path is observed in the initial shop. Changing its meaning deliberately stresses this rule.
        path=raw.get('facets',{})
        scoped=path.get('color')if isinstance(path,dict)and not any(k in raw for k in ('color','blend')) else None
        if scoped=='unknown':scoped=None
        out.append(dict(shape=name,want=expected,absorb_full=bool(m._g(rec)),baseline=got,flatten=broad(raw),known_path=scoped,raw=json.dumps(part)))
    return out
def update(m,mode):
    s=shop(m);s.id_key='id'
    block={'id':'p-123456789abc','aisle':'devices','price':99}
    observations=[dict(block,traits={'spindle':'11 mm','color':'red'})]*3+[dict(block,traits={'frequency':'77 hz','color':'blue'})]*3
    seen=[]; builds=0
    for i,r in enumerate(observations):
        prev=s.full.get(block['id'],{}).get('traits')
        s.absorb(r)
        if mode=='row' or mode=='changed' and prev!=r['traits']:s.unit_cache=(-1,{});s.word_cache=(-1,set())
        builds+=s.word_cache[0]!=len(s.full)
        words=s.record_words('keys');units=s.unit_sizes()
        seen.append(dict(step=i+1,rows_rev=s.rows_rev,details=len(s.full),words=sorted(words),units=units,is_current=('frequency'in words and 'hz'in units and 'mm'not in units)if i>=3 else (bool(words & {'spindle','spindl'}) and 'mm'in units)))
    return dict(builds=builds,observations=seen)
def grounded(m):
    tasks={r['no']:r for r in read('tasks')}
    rows=[]
    for e in read('episodes'):
        t=tasks[e['no']]
        if not t['property']:continue
        for turn in '12':
            answer=e['reply'+turn]
            if not answer or answer not in e['reply_with_specific_value'].split(' | '):continue
            val=t['customer_value_or_resolved_reference'].replace('≤','at most').replace('≥','at least')
            if 'listing' in answer:continue
            s=shop(m)
            key=t['property']
            text=key+': '+val
            a=s.grounded_needs([(1,e['question'+turn],answer)],dict(needs=[dict(item=1,need=text)]))
            rows.append(dict(no=e['no'],run=e['run'],turn=turn,proposal=text,retained=bool(a['needs']),url=e['url']))
    return rows
def main(q,out):
    base=load(q,'base110'); joint=load(q,'joint')
    rows=interviews(base)
    assert rows==interviews(joint)==interviews(load(q,'v97'))
    summary=defaultdict(Counter)
    details=[]
    for k,r in rows.items():
        rule,cap,rev,kit,shape,reserve,target=k
        for policy,v in r.items():
            b=r['baseline']['ok']; t=v['ok']
            for side in ('all',rule,'cap'+str(cap),shape,'kit' if kit else 'single','reserved' if reserve else 'free'):
                summary[policy+'/'+side].update(n=1,ok=t,gain=t and not b,lost=b and not t,contacts=v['contacts'])
            details.append(dict(rule=rule,cap=cap,reversed=rev,kit=kit,shape=shape,reserve=reserve,target=target,policy=policy,**v))
    save(out,'contacts',details)
    responses=heard(base); new=grounded(base)
    assert responses==heard(joint) and new==grounded(joint)
    save(out,'attribution',responses)
    save(out,'disclosures',new)
    shapes=typed(base)
    assert shapes==typed(joint)
    save(out,'shapes',shapes)
    updates={p:update(base,p)for p in ('baseline','row','changed')}
    assert updates=={p:update(joint,p)for p in updates}
    stats={p:dict(correct=sum(r[p]==r['want']for r in shapes),lost=[r['shape']for r in shapes if r[p]!=r['want']==r['baseline']],gained=[r['shape']for r in shapes if r[p]==r['want']!=r['baseline']])for p in ('baseline','flatten','known_path')}
    report=dict(summary=summary,shape=stats,updates=updates,direct=Counter('kept' if r['retained'] else 'dropped' for r in new))
    (out/"adapt-Codex.json").write_text(json.dumps(report,indent=1,sort_keys=True)+chr(10))
    print({k:v for k,v in summary.items()if k.endswith('/all')},stats,report['direct'])
    print(updates['baseline']['observations'][-1])
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
