import gzip, json, os
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
def load(run, side, case):
    return json.load(gzip.open(os.path.join(P,run,side,case+'.json.gz')))['cases']
for case in ['r16-multi-reproduce','r16-multi-unit-mislabel']:
    a=load('release-tests-3','current',case); b=load('release-tests-4','current',case)
    for ca,cb in zip(a,b):
        for i,(x,y) in enumerate(zip(ca['episodes'],cb['episodes'])):
            ks=sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k) and k not in ('pid',))
            if ks: print(case, ca['label'], i, x.get('candidate',{}).get('file'), ks, x.get('env_steps'), y.get('env_steps'), x.get('inference_calls'), y.get('inference_calls'))
