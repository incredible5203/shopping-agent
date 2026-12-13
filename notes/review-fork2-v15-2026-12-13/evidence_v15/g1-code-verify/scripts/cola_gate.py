import json, sys, os, re, glob
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def heard(a): 
    a=(a or '').lower()
    return 'single' in a and 'pack' in a
rows=[]
for d in sorted(os.listdir(E)):
    for f in glob.glob(E+d+'/events/*6fd2a792df*.json'):
        try: ev=json.load(open(f))
        except Exception as e: continue
        if not isinstance(ev,list): continue
        subj = 'subject' in d
        msgs=[]
        for i,x in enumerate(ev):
            if x.get('kind')=='ask':
                prev = ev[i-1] if i>0 else {}
                nxt = ev[i+1] if i+1<len(ev) else {}
                src='interview'
                if prev.get('kind')=='gate': src='gate:'+str(prev.get('stage'))
                if nxt.get('kind')=='code_gate': src='code_gate:'+str(nxt.get('stage'))
                if nxt.get('kind')=='total_told' or prev.get('kind')=='total_told': src='total'
                msgs.append((src, x.get('q',''), x.get('a','')))
        # the cola part: in baskets the question must be about cola for interview asks; gate msgs may be any
        inter_heard = any(heard(a) for s,q,a in msgs if s=='interview')
        gate_msgs=[(s,q,a) for s,q,a in msgs if s.startswith('gate:choose') or s.startswith('code_gate:choose')]
        gate_heard = any(heard(a) for s,q,a in gate_msgs)
        rows.append((d, os.path.basename(f), subj, len(msgs), inter_heard, len(gate_msgs), gate_heard, [s for s,_,_ in msgs]))
for r in rows: print(r)
def tally(sel):
    cand=[r for r in rows if sel(r) and r[5]>0 and not r[4]]
    return len(cand), sum(r[6] for r in cand)
print('subject: gate sent & interview not heard -> n, gate heard:', tally(lambda r:r[2]))
print('older  : gate sent & interview not heard -> n, gate heard:', tally(lambda r:not r[2]))
print('subject single-task:', tally(lambda r:r[2] and '+' not in r[1]), 'basket:', tally(lambda r:r[2] and '+' in r[1]))
print('interview heard on subject:', sum(r[4] for r in rows if r[2]), 'of', sum(1 for r in rows if r[2]))
