import gzip, json, glob, collections, sys, os
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
TRAIN52='06b1d546-b2a6-7e6d-8000-5092ead76fef'; SASU='06b18422-cab0-7988-8000-c61201e76116'
def load(r):
    sel=json.load(open(H+r+'/race-selection.json'))
    eps={}
    for f in glob.glob(H+r+'/race/*/*/problems.json.gz'):
        av=f.split('/')[-2]
        d=json.load(gzip.open(f)); b=d.get('body',d)
        for g in b.get('generated_results',[]):
            for it in (g.get('items') or {}).get('items',[]):
                eps[it['episode_result_id']]=(av,it)
    return sel, eps
for r in ['race52-2026-12-13/raw2']:
    sel,eps=load(r)
    print(json.dumps(sel)[:600])
    c=collections.defaultdict(collections.Counter)
    for eid,(av,it) in eps.items():
        if av not in (TRAIN52,SASU): continue
        p=H+r+f'/feedback/{eid[:2]}/{eid}.json.gz'
        if not os.path.exists(p): c[av]['nofb']+=1; continue
        b=json.load(gzip.open(p)); b=b.get('body',b)
        c[av][b.get('failure_category')]+=1
    for av in c: print(av, dict(c[av]))
