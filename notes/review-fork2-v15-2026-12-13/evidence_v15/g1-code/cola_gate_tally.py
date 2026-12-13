# For every local recording of the cola task (alone or in a basket): which message first drew "single" (interview, choose gate, other), from the events (read-only).
import json, glob, os, re, sys, collections
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
SINGLE=re.compile(r'\bsingle\b', re.I)
rows=[]; c=collections.Counter()
for f in sorted(glob.glob(E+'run*/events/*t-6fd2a792df*.json')):
    run=f.split('/')[-3]; ep=os.path.basename(f)[:-5]
    try: d=json.load(open(f))
    except Exception: continue
    gate_texts=set()
    for e in d:
        if e.get('kind') in ('gate','code_gate') and e.get('stage')=='choose':
            call=e.get('call') or {}
            if isinstance(call,dict):
                for v in (call.get('args') or {}).values():
                    if isinstance(v,str): gate_texts.add(v.strip())
            if e.get('kind')=='code_gate': gate_texts.add(str(e.get('text') or '').strip())
    first=None; n=0; gate_sent=0
    for e in d:
        if e.get('kind') in ('ask','late_ask'):
            n+=1
            q=str(e.get('q') or '').strip(); a=str(e.get('a') or '')
            src='gate' if any(q[:80]==g[:80] for g in gate_texts if g) else ('late' if e.get('kind')=='late_ask' else 'interview')
            if src=='gate': gate_sent+=1
            if first is None and SINGLE.search(a) and re.search(r'pack', a, re.I): first=(n,src,q[:70])
        if e.get('kind')=='code_gate' and e.get('stage')=='choose':
            gate_sent+=1
            if first is None and SINGLE.search(str(e.get('reply') or '')): first=('code',"gate",str(e.get('text'))[:70])
    key=('heard by '+first[1]) if first else 'not heard'
    c[(key, 'gate msg sent' if gate_sent else 'no gate msg')]+=1
    rows.append((run,ep,key,gate_sent,first))
for r in rows: print(r[0][:34].ljust(34), r[1][:44].ljust(44), r[2].ljust(18), 'gate_msgs', r[3], (r[4][2] if r[4] else ''))
print()
for k,v in sorted(c.items()): print(k, v)
