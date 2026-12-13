# Compare the plan-model request (and first messages) of t-6fd2a792df in v14's run68 and v15's run72 (recordings, read-only).
import json, sys, re, difflib
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def calls(run, ep):
    out=[]
    for line in open(E+run+'/calls.jsonl'):
        r=json.loads(line)
        if r.get('episode')==ep: out.append(r)
    return out
def is_plan(r):
    c=r['request']['messages'][-1]['content']
    return isinstance(c,str) and 'ATTRIBUTE KEYS SEEN' in c
for run in ['run68-f2v14-subject-replica','run70-f2v14-subject-replica-rerun','run72-f2v15-subject-replica','run66-f2v13-subject-replica']:
    cs=calls(run,'X0:t-6fd2a792df')
    if not cs: print(run,'no episode'); continue
    plans=[r for r in cs if is_plan(r)]
    print('==',run,'calls',len(cs),'plan calls',len(plans), 'plan at call', [r['call'] for r in plans])
    for p in plans[:1]:
        c=p['request']['messages'][-1]['content']
        head=c.split('\n\nREQUEST:')[0]
        m=re.findall(r'\b(\d+) (?:question|message)s?\b', head)
        print('   COUNT-like numbers in plan head:', m[:6])
        keys=c.split('ATTRIBUTE KEYS SEEN:\n')[1][:1800]
        print('   ATTRIBUTE KEYS SEEN:\n      '+keys.replace('\n','\n      ')[:1800])
        resp=p.get('response') or p.get('reply') or p.get('text')
        print('   response:', str(resp)[:600])
    globals().setdefault('P',{})[run]=plans[0]['request']['messages'][-1]['content'] if plans else ''
a=P.get('run68-f2v14-subject-replica',''); b=P.get('run72-f2v15-subject-replica','')
print('\n=== plan prompt run68 (v14) vs run72 (v15): identical =', a==b)
for x in difflib.unified_diff(a.splitlines(), b.splitlines(), 'run68', 'run72', lineterm='', n=0): print(x[:300])
