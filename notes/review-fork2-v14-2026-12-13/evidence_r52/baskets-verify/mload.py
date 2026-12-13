"""Generic message loader for races 50-52: per run, message steps (shopper_message set or error on a message-like call).
python3 -I -B mload.py RAW OUT.pkl"""
import json,gzip,sys,pickle,glob
raw,out=sys.argv[1],sys.argv[2]
sel=json.load(open(raw+'/race-selection.json'))['agents']
runs=[]
for a in sel:
    p=f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    try: doc=json.load(gzip.open(p))
    except FileNotFoundError: continue
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid=it.get('episode_result_id')
            if not eid: continue
            fp=f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
            try: b=json.load(gzip.open(fp))['body']
            except FileNotFoundError: continue
            msgs=[]; errs=0; tools=[]
            for st in b.get('interaction') or []:
                for c in st.get('calls') or []:
                    tools.append((st['step_index'],c.get('tool_name')))
                    o=c.get('observation')
                    if isinstance(o,dict) and o.get('error')=='budget_exceeded': errs+=1
                if st.get('shopper_message') is not None or st.get('message') is not None:
                    msgs.append((st['step_index'],str(st.get('message')),str(st.get('shopper_message')),st['calls'][0]['tool_name'] if st.get('calls') else None))
            runs.append(dict(agent=a['agent_name'],task=b['task_id'],family=b['family'],val=it['validator_hotkey'][:6],passed=bool(b.get('passed')),
                             cat=b.get('failure_category'),term=b.get('termination_code'),steps=b.get('step_count'),msgs=msgs,budget_err=errs,tools=tools))
pickle.dump(runs,open(out,'wb')); print(len(runs))
