import pickle, json, collections, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc2-data/e50.pkl','rb'))
print(len(eps), collections.Counter(e['agent'] for e in eps))
e = next(e for e in eps if e['agent'].startswith('sasu') and not e.get('missing') and len(e['msgs'])>=3 and e['passed'])
print({k:v for k,v in e.items() if k not in ('interaction','msgs','tools')})
for m in e['msgs']: print(m)
inter = e['interaction']
print(type(inter), len(inter))
print(json.dumps(inter[0])[:3000])
print(collections.Counter(c.get('tool_name') for s in inter for c in s.get('calls') or []))
