import json, sys
from collections import Counter, defaultdict
P='notes/six-candidate-r16-remediation/paired/release-tests/'
c=json.load(open(P+'comparison.json'))
ch=c['changed']
rows=[]
for k,v in ch.items():
    for e in v.get('episodes',[]):
        if not e['adjudication_required']: continue
        d=e['differences'] or {}
        r={'node':k,'index':e['index'],'cat':e['category'],'file':(e.get('candidate') or {}).get('file'),
           'outcomes':v.get('outcomes'),'diff_keys':sorted(d)}
        if 'order' in d: r['order']=d['order']
        if 'world' in d:
            wa,wb=d['world']['a'] or {},d['world']['b'] or {}
            r['world_keys']=sorted(x for x in set(wa)|set(wb) if wa.get(x)!=wb.get(x))
        if 'terminal_calls' in d: r['terminal']=d['terminal_calls']
        if 'dialogue' in d:
            da=[(x.get('text'),x.get('reply')) for x in (d['dialogue']['a'] or [])]
            db=[(x.get('text'),x.get('reply')) for x in (d['dialogue']['b'] or [])]
            r['dlg_a']=da; r['dlg_b']=db
        if 'resources' in d:
            ra,rb=d['resources']['a'],d['resources']['b']
            r['res']={'steps':[ra.get('env_steps'),rb.get('env_steps')],'inf':[ra.get('inference_calls'),rb.get('inference_calls')],
                      'counts':[ra.get('env_counts'),rb.get('env_counts')]}
        if 'sequence' in d:
            r['seq_a']=[s[0]+(':'+json.dumps(s[1],sort_keys=True)[:80]) for s in (d['sequence']['a'] or [])]
            r['seq_b']=[s[0]+(':'+json.dumps(s[1],sort_keys=True)[:80]) for s in (d['sequence']['b'] or [])]
        if 'exceptions' in d: r['exc']=d['exceptions']
        rows.append(r)
out='/tmp/claude-1000/s/299790369037/scratchpad/adjudication/r16/digest.jsonl'
with open(out,'w') as f:
    for r in rows: f.write(json.dumps(r,sort_keys=True)+'\n')
print(len(rows))
print(Counter(r['cat'] for r in rows))
print(Counter(tuple(r['diff_keys']) for r in rows))
