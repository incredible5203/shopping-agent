import json,sys
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
for r in ['run66-f2v13-subject-replica','run68-f2v14-subject-replica','run72-f2v15-subject-replica']:
    print('==', r)
    e=json.load(open(E+r+'/events/X0-t-6fd2a792df.json'))
    for x in e:
        if x['kind']=='brief': print('process', x['brief'].get('process'), 'messages', x['brief'].get('messages'), 'ask_first', x['brief'].get('ask_first'))
        if x['kind'] in ('ask','gate','code_gate','plan','check','end'):
            print(x['kind'], json.dumps({k:v for k,v in x.items() if k!='kind'})[:300])
    for l in open(E+r+'/episodes.jsonl'):
        d=json.loads(l)
        if d['task']=='t-6fd2a792df': print('verdict', d['verdict']['category'], d['orders'])
