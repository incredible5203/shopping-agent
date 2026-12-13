import gzip, json, glob, sys, collections
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
SIGS=['Before I end without a purchase','Before I choose','here is what the shelf offers','Before I place the order']
c=collections.Counter()
for r in ['race49-2026-12-10/raw','race50-2026-12-11/raw','race51-2026-12-12/raw','race52-2026-12-13/raw2']:
    for f in glob.glob(H+r+'/feedback/*/*.json.gz'):
        b=json.load(gzip.open(f)); b=b.get('body',b)
        for s in b['interaction']:
            m=s.get('message')
            if not m: continue
            for sig in SIGS:
                if sig in m: c[(r[:6],sig)]+=1
for k in sorted(c): print(k, c[k])
print('total keys', len(c))
