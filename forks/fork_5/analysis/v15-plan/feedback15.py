"""Reconcile released observations. No requests, prompts or hidden grading rules are reconstructed."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core15 import *
INDEX='agent-versions/'+ID+'/'
def capture(prefix):
    files={INDEX+key:Path(prefix+'part-'+key+'.json') for key in ('status','runs','problems?phase=QUALIFYING')}
    for run in json.loads(files[INDEX+'problems?phase=QUALIFYING'].read_bytes())['generated_results']:
        for row in run['items']['items']:
            i=row['episode_result_id']
            files['episode-results/'+i+'/feedback']=Path(prefix+'fb-'+i+'.json')
    return {k:v.read_text() for k,v in files.items()}

def products(v):
    if isinstance(v,dict):
        if 'id' in v and 'name' in v:yield v
        for z in v.values():yield from products(z)
    elif isinstance(v,list):
        for z in v:yield from products(z)

def episode(r):
    calls=[c for it in r['interaction'] for c in it['calls']]
    assert r['outcome']=='completed' and r['query'] is None
    assert len(calls)==r['tool_call_count']==r['step_count']
    finds,asked,edits,views,gaps,known,reads=[],[],[],{},[],defaultdict(set),[]
    revisits,cart=[],set()
    for n,c in enumerate(calls,1):
        a,b,o=c['args'],c['tool_name'],c['observation']
        if b=='find_goods':
            q=a['free_search_for']
            cur=a.get('token_token')
            if cur and cur not in known[q]:gaps.append([n,q,cur])
            if o.get('further'):known[q].add(o['further'])
            finds.append([n,q,cur,o.get('count_count'),[p['id'] for p in products(o)]])
        elif b=='contact_customer':asked.append([n,a['note_text'],o['value']])
        elif b=='put_quantity':
            i=a['article']
            if a['verb_type']=='plus':
                if any(e[2]==i and e[1]=='discard' for e in edits):revisits.append([n,i])
                cart.add(i)
            else:cart.discard(i)
            edits.append([n,a['verb_type'],i,a['count_needed']])
        if b in ('contrast_products','detail_product'):reads.append(n)
        for p in products(o):
            i=p['id']
            v=views.setdefault(i,dict(first=n,price=p.get('price'),name=p['name'],aisle=p.get('aisle_name')))
            if p.get('facts') and 'detail' not in v:v.update(detail=n,facts=p['facts'])
    end=calls[-1]['tool_name']
    assert end==dict(placed_order='submit_purchase',declined='decline')[r['termination_code']]
    return dict(passed=r['passed'],category=r['failure_category'],end=end,steps=len(calls),
                episode=r['episode_result_id'],search=finds,gaps=gaps,asked=asked,edits=edits,returns=revisits,
                last_adds=sorted(cart),products=views,reads=reads)

def analyze(raw):
    obj={k:json.loads(v) for k,v in raw.items()}
    status=obj[INDEX+'status']
    assert status['agent_version_id']==ID and status['final_score']==.8667 and status['agent_name']=='jasmine'
    runs={r['eval_run_id']:r for r in obj[INDEX+'runs'] if r['phase']=='QUALIFYING' and r['is_included']}
    tasks=defaultdict(dict)
    seen=set()
    for g in obj[INDEX+'problems?phase=QUALIFYING']['generated_results']:
        identity=g['identity']
        k=identity['eval_run_id']
        assert identity['agent_version_id']==ID and k in runs and identity['detail_released']
        assert identity['status']==runs[k]['status']=='SUCCESS'
        totals=0
        for row in g['items']['items']:
            i=row['episode_result_id']
            r=obj['episode-results/'+i+'/feedback']
            assert i==r['episode_result_id'] and r['phase']=='QUALIFYING' and row['eval_run_id']==k
            assert row['item_id']==r['task_id'] and row['step_count']==r['step_count']
            assert (row['verdict_status']=='passed')==r['passed']==bool(r['paid_reward'])
            assert k not in tasks[r['task_id']] and i not in seen
            seen.add(i)
            tasks[r['task_id']][k]=episode(r)
            totals+=int(r['passed'])
        assert len(g['items']['items'])==30 and round(totals/30,4)==runs[k]['validator_score']
    assert len(runs)==2 and len(tasks)==30 and len(seen)==60 and len(obj)==63
    out=[]
    for task,rows in sorted(tasks.items()):
        assert rows.keys()==runs.keys()
        for k,r in rows.items():
            other=next(a for key,a in rows.items() if key!=k)
            witness=other['last_adds'] if other['passed'] and other['end']=='submit_purchase' else []
            ids=r['products']
            seen=[ids.get(i,{}).get('first') for i in witness]
            detail=[ids.get(i,{}).get('detail') for i in witness]
            q=[s for _,s,_ in r['asked']]
            repeated=[]
            for text in q:
                m=re.match('What (.*?) would you like for ',text)
                if m:repeated.extend(re.split(', | or ',m[1]))
            out.append(dict(task=task,score=runs[k]['validator_score'],episode=r['episode'],passed=int(r['passed']),
                category=r['category'] or '',end=r['end'],steps=r['steps'],find=len(r['search']),detail=len(r['reads']),
                questions=len(q),same_answers=int([a[2] for a in r['asked']]==[a[2] for a in other['asked']]),
                repeated=len(repeated)-len(set(repeated)),edits=len(r['edits']),returns=len(r['returns']),
                cursors=sum(bool(s[2]) for s in r['search']),unlinked=len(r['gaps']),lines=' '.join(r['last_adds']),
                passed_peer=' '.join(witness),peer_seen=' '.join(str(v) for v in seen),peer_detail=' '.join(str(v) for v in detail)))
    bio={}
    for passed in (0,1):
        a=[r for r in out if r['passed']==passed]
        bio[str(passed)]=dict(n=len(a),totals={k:sum(r[k] for r in a) for k in ('steps','find','detail','questions','edits','returns','cursors','unlinked')},
            episodes={k:sum(bool(r[k]) for r in a) for k in ('same_answers','repeated','returns','unlinked')},
            endings=Counter(r['end'] for r in a),causes=Counter(r['category'] for r in a))
    sink=io.StringIO()
    w=csv.DictWriter(sink,list(out[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
    info=normalize(dict(status=status,groups=bio,runs={k:dict(score=r['validator_score'],requests=r['inference_total'],
             errors=r['inference_failure_count'],cost=r['sandbox_metadata']['inference_cost_usd']) for k,r in runs.items()},
             pairs=Counter(sum(x['passed'] for x in rows.values()) for rows in tasks.values()),
             endpoints={k:sha(v.encode()) for k,v in raw.items()}))
    return sink.getvalue(),normalize(tasks),info
if __name__=='__main__':
    assert __debug__
    source=capture(sys.argv[1]) if len(sys.argv)>1 else read('public.json.xz')
    table,rows,info=analyze(source)
    if len(sys.argv)>1:write('public.json.xz',source)
    write('episodes.csv',table)
    write('observations.json.xz',rows)
    write('observations.json',info)
    print(info['groups'],info['pairs'])
