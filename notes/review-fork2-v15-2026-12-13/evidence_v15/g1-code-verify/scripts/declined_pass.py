import gzip, json, glob, collections, sys, re
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
MSGRE=re.compile(r'ask|say|message|contact|shopper|customer|buyer', re.I)
for r in ['race49-2026-12-10/raw','race50-2026-12-11/raw','race51-2026-12-12/raw','race52-2026-12-13/raw2']:
    c=collections.Counter(); ex=[]
    for f in glob.glob(H+r+'/feedback/*/*.json.gz'):
        b=json.load(gzip.open(f)); b=b.get('body',b)
        if b.get('termination_code')!='declined': continue
        steps=b['interaction']; last=max((s['step_index'] for s in steps), default=0)
        late=[s.get('message') for s in steps if s.get('message') is not None and s['step_index']>last-3]
        key=('passed' if b.get('passed') else 'failed', b.get('failure_category'), 'late_msg' if late else 'no_late_msg')
        c[key]+=1
        if late and b.get('passed') and len(ex)<4: ex.append(late[-1][:160])
    print(r[:6], sorted(c.items(), key=lambda x:-x[1]))
    for e in ex: print('   ex:', e)
