import json,gzip,sys
p=sys.argv[1]
b=json.load(gzip.open(p))['body']
print({k:v for k,v in b.items() if not isinstance(v,(list,dict))})
for s in b['interaction']:
    print('--step',s.get('step_index'),'turn',s.get('turn'), [k for k in s if k not in ('calls',)])
    for c in s.get('calls') or []:
        o=json.dumps(c.get('observation'))
        print('  ',c.get('tool_name'),json.dumps(c.get('args'))[:300],'=>',o[:int(sys.argv[2]) if len(sys.argv)>2 else 300])
    for k in s:
        if k not in ('calls','step_index','turn') and s[k]:
            print('   ',k,':',str(s[k])[:400])
