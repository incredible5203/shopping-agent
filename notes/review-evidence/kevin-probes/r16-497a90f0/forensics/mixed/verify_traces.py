import json, glob, collections, re
R='/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/mind'
runmap={}
for f in glob.glob(R+'/run-details/*.json'):
    d=json.load(open(f))['response']
    for it in d['items']['items']: runmap[it['episode_result_id']]=d['eval_run_id']
tools=collections.Counter(); end=collections.Counter(); term=collections.Counter()
zero=0; per_run=collections.defaultdict(lambda: collections.Counter()); loops=[]; nopref=[]; msgs=0
NOPREF=re.compile(r"no preference|won't be fussed|anything works|any of them|open on that|no opinion|surprise me|leave that open|whatever|pick whichever|nothing in particular", re.I)
for f in sorted(glob.glob(R+'/feedback/*.json')):
    d=json.load(open(f))['response']; run=runmap[d['episode_result_id']][:13]
    end[d['end_reason']]+=1; term[d['termination_code']]+=1
    if d['step_count']==0: zero+=1; per_run[run]['zero']+=1
    per_run[run]['eps']+=1; per_run[run]['steps']+=d['step_count']
    prev=None
    for st in d['interaction']:
        for c in st['calls']:
            tools[c['tool_name']]+=1; per_run[run][c['tool_name']]+=1
            if c['tool_name']=='contact_customer':
                msgs+=1
                q=c['args']['note_text']; a=c['observation'].get('value','')
                if q.startswith('Do you withdraw this unresolved condition'):
                    loops.append({'task':d['task_id'],'run':run,'step':st['step_index'],'prev_reply':prev,'question':q[:160],'reply':a})
                if NOPREF.search(a): nopref.append((d['task_id'],run,a))
                prev=a
out={'episodes':sum(end.values()),'zero_step':zero,'end':dict(end),'termination':dict(term),'tools':dict(tools),'world_calls':sum(tools.values()),
     'messages':msgs,'withdrawal_questions':len(loops),'withdrawal_detail':loops,'no_preference_replies':len(nopref),'no_pref_detail':nopref,
     'per_run':{k:dict(v) for k,v in per_run.items()}}
print(json.dumps(out,indent=1))
