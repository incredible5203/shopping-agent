import gzip, json, os
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
def load(run, side, case):
    return json.load(gzip.open(os.path.join(P,run,side,case+'.json.gz')))['cases']
for case in ['r16-mixed-conflict-x1-current','r16-mixed-f3','r16-mixed-nopref','r17-assessment-mixed-p12','r17-assessment-mixed-p12-exact-event']:
    a=load('release-tests-3','current',case); b=load('release-tests-4','current',case)
    print(case, [len(c['episodes']) for c in a], [len(c['episodes']) for c in b])
    for ca,cb in zip(a,b):
        n=0
        for i,(x,y) in enumerate(zip(ca['episodes'],cb['episodes'])):
            ks=sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k) and k not in ('pid',))
            if ks and ks!=['candidate']:
                print('  ', i, x.get('candidate',{}).get('file'), ks, x.get('env_steps'), y.get('env_steps'), x.get('inference_calls'), y.get('inference_calls'), json.dumps(x.get('world',{}).get('orders'))[:80], json.dumps(y.get('world',{}).get('orders'))[:80])
            elif ks: n+=1
        print('   candidate-only diffs:', n)
