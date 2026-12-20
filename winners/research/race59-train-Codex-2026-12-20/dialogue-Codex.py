"""Count exact questions and repeat intents separately. All labels are retrospective."""
import sys,json,collections as C,csv,lzma,re
from pathlib import Path
w=Path(sys.argv[1]).resolve()
j=w.parent
L=Path(__file__).parent
sys.path.insert(0,str(w/'iso/problems/work'))
from classify import cls
train=json.loads((L/'roster-Codex.json').read_bytes())
entry={i['episode_result_id']:i for g in train['generated_results']for i in g['items']['items']}
assert len(entry)==180 and train['agent_version_id']=='06b26d36-abea-706f-8000-2f8a448b8448'
# Manual extension on unseen wording, for analysis only. Preserve original labels for the handoff.
def label(t):
    if t.startswith(('Anything works for me on that one','No view on that whatsoever',"That's a matter on which I hold no view")):return 'indifferent'
    if t.startswith(("Don't pile them on",'Slow down, one subject',"That's a bundle of questions",'Too many in one go')):return 'one_at_a_time'
    return cls(t)
def study(rows,f):
    grouped=C.defaultdict(list)
    by=C.defaultdict(C.Counter)
    hist=C.Counter()
    repeated=C.Counter()
    examples=[]
    for e,t,world,passed,turns in rows:
        rec=by[world]
        rec['episodes']+=1
        rec['passed']+=int(passed)
        rec['any_need']+=any(f(a)=='disclosure' for _,q,a in turns)
        rec['multiple_need']+=sum(f(a)=='disclosure' for _,q,a in turns)>1
        rec['repeated_wording']+=len({q for i,q,a in turns})<len(turns)
        rec['multi_text_one_intent']+=any(len({a for _,_,a in turns if f(a)==k})>1 for k in ('one_at_a_time','confused','indifferent','ack'))
        for i,(_,q,a) in enumerate(turns):
            assert q and a
            k=f(a)
            rec[k]+=1
            grouped[t,q].append((e,a,k))
            fmt='or_list'if re.match(r'^What .+? or .+? would you like for ',q)else 'plain' if re.match(r'^What .+? would you like for ',q)else 'other'
            hist[fmt+'/'+k]+=1
            if i:
                pk=f(turns[i-1][2])
                if pk in ('confused','one_at_a_time'):
                    rec[pk+'_followed']+=1
                    rec[pk+'_then_need']+=k=='disclosure'
    for (t,q),g in sorted(grouped.items()):
        if len(set(e for e,_,_ in g))<2:continue
        repeated['groups']+=1
        if len(set(a for _,a,_ in g))<2:continue
        repeated['different']+=1
        labels=set(k for _,_,k in g)
        if len(labels)>1: repeated['different_class']+=1
        else:
            k=next(iter(labels))
            repeated[k]+=1
            if k=='disclosure':
                examples.append(dict(task=t,question=q,answers=list(dict.fromkeys(a for _,a,_ in g))))
    total=C.Counter()
    for rec in by.values():total.update(rec)
    return dict(by=by,total=total,same_task_question=repeated,question_form=hist,different_disclosures=examples)
def own():
    rows=[];obs=C.defaultdict(C.Counter);finger=set()
    with lzma.open(L/'feedback-Codex.jsonl.xz')as st:
        for line in st:
            d=json.loads(line)
            eid=d['episode_result_id']
            assert eid not in finger
            finger.add(eid)
            i=entry[eid]
            t=d['task_id'];world=d['family']; steps=d['interaction']
            assert t==i['item_id']and world==i['family']and d['phase']=='RACE'and d['query'] is None
            assert d['passed']==(i['verdict_status']=='passed')
            a=obs[world]
            a[d['termination_code']]+=1
            a[d['failure_category']or'passed']+=1
            calls=[c for s in steps for c in s['calls']]
            writes=[z for z,c in enumerate(calls) if c['tool_name'] in ('ItemStash','HoldItem','set_to_basket')]
            views=[z for z,c in enumerate(calls) if c['tool_name'] in ('ListMyItems','BagList','bag_summary')]
            a['write']+=bool(writes)
            a['view_after_write']+=bool(writes and views and max(views)>min(writes))
            a['read_after_last_write']+=bool(writes and views and max(views)>max(writes))
            a['repeated_reads']+=len(views)>1
            a['view_count']+=len(views)
            a['write_count']+=len(writes)
            a['message_errors']+=sum(bool(c.get('error_code')) for c in calls if c['tool_name']in('ShopperMessage','MessageBuyer','message_shopper'))
            turns=[[s['step_index'],s['message'],s['shopper_message'].strip()]for s in steps if s.get('shopper_message')]
            rows.append([eid,t,world,d['passed'],turns])
    assert finger==entry.keys()
    return rows,obs
rows,obs=own()
db={}
for r in (57,58,59):
    raw=[json.loads(l)for l in (j/f'turns{r}.jsonl').read_text().splitlines()]
    db[str(r)]=study(raw,cls)
    if r==58:
        with (L.parent/'race58-2026-12-19/episodes.csv').open()as stream:
            trainids={d['url'].split('/')[-2] for d in csv.DictReader(stream)if d['agent']=='train'}
        assert len(trainids)==180
        db['train58']=study([z for z in raw if z[0]in trainids],cls)
assert {x[1]for x in rows}=={x[1]for x in raw}
assert {x[0]for x in rows}.isdisjoint(x[0]for x in raw)
m=json.loads((w/'official/r59/markety-problems-59.json').read_bytes())
ids={i['episode_result_id'] for b in m['generated_results']for i in b['items']['items']}
assert len(ids)==180 and ids=={a[0]for a in raw}
assert all(cls(t)==label(t) for a in raw for _,q,t in a[-1])
db['train59']=study(rows,label)
db['both59']=study(raw+rows,label)
db['train59']['outcomes']=obs
db['train59']['uncorrected']=dict(C.Counter(cls(a) for x in rows for _,_,a in x[-1]))
prior={a for x in raw for _,_,a in x[-1]}
fresh=C.Counter(a for x in rows for _,_,a in x[-1] if a not in prior)
db['train59']['new_texts']=len(fresh)
db['train59']['manual']={a:dict(count=n,before=cls(a),after=label(a))for a,n in fresh.items()if cls(a)!=label(a)}
def paired(rows):
    a=C.Counter()
    for e,t,world,passed,turns in rows:a[t]+=int(passed)
    assert len(a)==90
    return a
a,b=paired(rows),paired(raw)
db['both59']['pass_pairs']=C.Counter(f'{a[t]} vs {b[t]}'for t in a)
db['both59']['by_task']={t:[a[t],b[t]]for t in a}
print(json.dumps(db,ensure_ascii=False,indent=1,sort_keys=True))
