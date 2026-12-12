"""t-2b39ddf3c1: v0/v8/v11 ruled_out of the 4 field-accepted listings under several possible brief wordings, on real states
(train run1 after step 32 with p-42e9 in cart; sasu_v8 run0 final checkout state)."""
import sys; sys.dont_write_bytecode=True
import os, pickle, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
eps=pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps50.pkl','rb'))
ACC=['p-2db2f439d7b2','p-9efd67343fbf','p-42e9025428f4','p-9e0f7a92b278']
W=['closure: buckle','closure type: buckle','fastening: buckle','style: buckle','buckle: yes','closure: buckle closure','buckle closure: yes']
V={n:E.Version(n) for n in ('v0','v8','v11')}
for tag,agent,run,upto_step in (('train run1 @32','train',1,32),('sasu_v8 run0 final','sasu_v8',0,None),('StaffOnly run1 final','StaffOnly',1,None)):
    e=[x for x in eps if x['task']=='t-2b39ddf3c1' and x['agent']==agent and x['run']==run][0]
    calls=E.calls_of(e['body'])
    k=max(i for i,c in enumerate(calls) if c['step']<=upto_step)+1 if upto_step else E.final_buy(calls)
    print('==',tag,'read listings:',end=' ')
    for w in W:
        row=[]
        for vn,ver in V.items():
            ep,_=E.build(ver,calls,k,[("women's flats and heels","Women's Flats and Heels",1,[w])])
            if w==W[0] and vn=='v0': print(sorted(ep.full))
            row.append(vn+':'+''.join('R' if (E.safe(ep.ruled_out,a,1) or '').startswith(w.split(':')[0]) or (E.safe(ep.ruled_out,a,1) and not str(E.safe(ep.ruled_out,a,1)).startswith('not read')) else ('-' if a in ep.full and ep.buyable(a) else 'n') for a in ACC))
        print('   %-24s'%w, '  '.join(row))
print('legend: per listing in order',ACC,'R=ruled out, -=passes, n=not read/not buyable in that state')
