import json,gzip,glob,collections,sys
RAW='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
files=glob.glob(RAW+'/feedback/*/*.json.gz')
keys=collections.Counter(); ex={}
argk=collections.Counter()
for f in files:
    b=json.load(gzip.open(f))['body']
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            t=c.get('tool_name'); o=c.get('observation')
            k=(t, tuple(sorted(o.keys())) if isinstance(o,dict) else type(o).__name__)
            keys[k]+=1
            ex.setdefault(k, json.dumps(o)[:250])
            argk[(t, tuple(sorted((c.get('args') or {}).keys())))]+=1
for k,v in sorted(keys.items(), key=lambda x:(x[0][0] or '',-x[1])):
    print(v, k, '|', ex[k][:200])
print('----args')
for k,v in sorted(argk.items(), key=lambda x:(x[0][0] or '',-x[1])): print(v,k)
