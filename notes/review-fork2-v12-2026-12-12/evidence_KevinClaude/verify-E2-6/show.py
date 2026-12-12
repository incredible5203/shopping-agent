import pickle, json, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-6/eps908.pkl','rb'))
agent, group = sys.argv[1], int(sys.argv[2])
W = int(sys.argv[3]) if len(sys.argv) > 3 else 400
e = [x for x in eps if x['agent']==agent and x['group']==group][0]
b = e['body']
print(agent, group, e['val'], 'passed', b['passed'], b['termination_code'], 'steps', b['step_count'])
for st in b['interaction']:
    for c in st['calls']:
        obs = c.get('observation')
        o = json.dumps(obs)
        if isinstance(obs, dict) and 'page_hits' in obs:
            hits = obs['page_hits']
            o = f"[{len(hits)} hits, matched={obs.get('result_matched')}, token={obs.get('follow_token')}] " + '; '.join(f"{h.get('id')}|{h.get('list_price')}|{h.get('title','')[:70]}" for h in hits)
        print(f"#{st['step_index']} turn={st.get('turn')} {c['tool_name']} {json.dumps(c['args'])[:300]} done={c.get('done')} err={c.get('error_code')}")
        print('     OBS:', o[:W])
    if st.get('shopper_message') or st.get('message'):
        print('     SHOPPER:', json.dumps(st.get('shopper_message'))[:600], '| MSG:', json.dumps(st.get('message'))[:600])
