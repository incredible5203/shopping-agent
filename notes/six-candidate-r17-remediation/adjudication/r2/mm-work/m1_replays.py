import gzip, json, glob, os, re
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
exec(open('m1_v19_v20.py').read().split('res={}')[0])
NEG = re.compile(r"\b(no|not|never|neither|nor|except|without|anything but)\b\s+(?!preference|thanks|opinion)[a-z]", re.I)
tot=0
for path in sorted(glob.glob(P+'release-tests-4/current/*.json.gz')):
    case=os.path.basename(path)[:-8]
    b=json.load(gzip.open(path)); 
    p3=P+'release-tests-3/current/'+case+'.json.gz'; c4=P+'release-tests-4/control/'+case+'.json.gz'
    a=json.load(gzip.open(p3)) if os.path.exists(p3) else None
    c=json.load(gzip.open(c4))
    for k,cb in enumerate(b.get('cases') or []):
        for i,e in enumerate(cb['episodes']):
            ident=(e.get('candidate') or {}).get('identity') or ''
            if 'basket_frontier' not in ident: continue
            tot+=1
            e3=a['cases'][k]['episodes'][i] if a else None
            ec=c['cases'][k]['episodes'][i]
            negr=[r for r in replies(e) if NEG.search(r)]
            if (e3 and ids(e3)!=ids(e)) or negr and ids(ec)!=ids(e):
                print(case, k, i, 'control', ids(ec), 'v19', e3 and ids(e3), 'v20', ids(e), negr[:2])
print('M1 replay episodes', tot)
