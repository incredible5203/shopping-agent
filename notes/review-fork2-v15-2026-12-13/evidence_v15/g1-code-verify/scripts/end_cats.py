import gzip, json, glob, collections, sys, os
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
RACES=['race49-2026-12-10/raw','race50-2026-12-11/raw','race51-2026-12-12/raw','race52-2026-12-13/raw2']
c=collections.defaultdict(collections.Counter)
allc=collections.defaultdict(collections.Counter)
for r in RACES:
    for f in glob.glob(H+r+'/feedback/*/*.json.gz'):
        b=json.load(gzip.open(f)); b=b.get('body',b)
        allc[r[:6]][(b.get('termination_code'), b.get('failure_category'))]+=1
for r in allc:
    print(r, sorted(allc[r].items(), key=lambda x:-x[1]))
