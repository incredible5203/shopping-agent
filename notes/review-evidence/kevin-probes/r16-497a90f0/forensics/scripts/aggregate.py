import json, glob, os, collections, sys
R='/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw'
out={}
for a in ['free','win','mind']:
    runs=json.load(open(f'{R}/{a}/runs.json'))['response']
    rr=[]
    for r in runs:
        rr.append({k:r.get(k) for k in ['eval_run_id','status','validator_score','inference_total','inference_failure_count','phase','suite_id']}|{'sandbox':r['sandbox_metadata'],'claimed':r['claimed_at'],'completed':r['completed_at'],'extra_keys':[k for k in r if k.startswith('_')], 'extra':{k:r[k] for k in r if k.startswith('_')}})
        # search sandbox metadata for any extra keys
    eps=[]
    for f in sorted(glob.glob(f'{R}/{a}/feedback/*.json')):
        d=json.load(open(f))['response']
        tools=collections.Counter()
        for it in d['interaction']:
            if it.get('kind') in ('tool_call','action') or 'tool' in it or 'name' in it:
                pass
        eps.append(d)
    c=collections.Counter()
    end=collections.Counter(); term=collections.Counter(); steps0=0; worldcalls=0; toolnames=collections.Counter(); kinds=collections.Counter()
    for d in eps:
        end[d['end_reason']]+=1; term[d['termination_code']]+=1
        if d['step_count']==0: steps0+=1
        for it in d['interaction']:
            kinds[it.get('type') or it.get('kind') or str(sorted(it.keys()))]+=1
    out[a]={'runs':rr,'n_eps':len(eps),'steps0':steps0,'end':dict(end),'term':dict(term),'interaction_kinds':dict(kinds),
            'passed':collections.Counter(str(d['passed']) for d in eps),'reward':sum(d['paid_reward'] for d in eps),
            'fail_cat':dict(collections.Counter(d['failure_category'] for d in eps))}
print(json.dumps(out,indent=1,default=str))
