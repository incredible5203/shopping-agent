import json,glob,collections
R='/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw'
for a in ['free','win','mind']:
    tools=collections.Counter(); errs=collections.Counter(); msgs=[]; per_ep=[]
    for f in sorted(glob.glob(f'{R}/{a}/feedback/*.json')):
        d=json.load(open(f))['response']
        n=0
        for st in d['interaction']:
            for c in st['calls']:
                tools[c['tool_name']]+=1; n+=1
                if c.get('error_code'): errs[c['error_code']]+=1
                if c['tool_name']=='contact_customer':
                    msgs.append((d['task_id'],c['args'],c['observation']))
            if st.get('message') or st.get('shopper_message'):
                pass
        per_ep.append((d['task_id'],d['step_count'],n,d['end_reason'],d['termination_code']))
    print('==',a,dict(tools),'errors',dict(errs))
    print(' steps distribution',collections.Counter(p[1] for p in per_ep))
    if a=='mind':
        for m in msgs: print('  MSG',m[0],json.dumps(m[1])[:300],'->',json.dumps(m[2])[:200])
