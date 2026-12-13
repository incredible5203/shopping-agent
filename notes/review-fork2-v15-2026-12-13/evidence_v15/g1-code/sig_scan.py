# Count fork code_gate signature messages in race feedback (any agent): "Before I end without a purchase", "Before I choose", "here is what the shelf offers".
import gzip, glob, sys, collections, json
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
races={'49':'race49-2026-12-10/raw','50':'race50-2026-12-11/raw','51':'race51-2026-12-12/raw','52':'race52-2026-12-13/raw2'}
SIG={'end_code':'Before I end without a purchase','choose_code':'Before I choose','shelf':'here is what the shelf offers','order_code':'Before I place the order'}
for r,p in races.items():
    c=collections.Counter(); ex={}
    files=glob.glob(H+p+'/feedback/*/*.json.gz')
    for f in files:
        raw=gzip.open(f).read().decode('utf-8','replace')
        for k,s in SIG.items():
            if s in raw:
                c[k]+=1
                if k not in ex:
                    b=json.loads(raw); b=b.get('body',b); ex[k]=(b.get('task_id'), b.get('family'))
    print(f'race {r}: feedback files {len(files)}; episodes containing:', dict(c), ex)
