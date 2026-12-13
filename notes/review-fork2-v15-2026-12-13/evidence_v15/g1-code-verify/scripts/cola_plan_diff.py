import json, sys, difflib
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def get(r, call):
    for l in open(E+r+'/calls.jsonl'):
        x=json.loads(l)
        if x.get('episode','').endswith('t-6fd2a792df') and x['call']==call:
            c=x['request']['messages'][0]['content']
            return c if isinstance(c,str) else '\n'.join(p.get('text','') for p in c)
a=get('run68-f2v14-subject-replica',6); b=get('run72-f2v15-subject-replica',6)
import re
print('COUNT run68:', re.findall(r'[Cc]hoose up to \d+', a), ' run72:', re.findall(r'[Cc]hoose up to \d+', b))
for l in difflib.unified_diff(a.splitlines(), b.splitlines(), 'run68 plan', 'run72 plan', n=0, lineterm=''):
    print(l[:400])
print('=== brief responses (call 2)')
for r in ['run68-f2v14-subject-replica','run72-f2v15-subject-replica']:
    for l in open(E+r+'/calls.jsonl'):
        x=json.loads(l)
        if x.get('episode','').endswith('t-6fd2a792df') and x['call']==2:
            resp=x['response']
            txt = json.dumps(resp)
            m = re.search(r'\{\\"items.*', txt)
            print(r, txt[:200])
