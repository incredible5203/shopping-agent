"""Replay K under the same scripts, including order and action hashes."""
from pathlib import Path
import sys
import csv, json, lzma
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import HERE,base,trial
import store, fresh, challenge, products, focus, pressure, consent
store.trial=trial
def width_panel():
    # The original driver runs its controls on import. Discard its write.
    with patch.object(fresh,'write',lambda *_:None):
        import width
    m=store.load('K')
    rows=csv.DictReader((HERE.parent/'width.csv').open())
    return [dict(arm='K',**width.once(m,r['order'].split(' / '),r['tolerant']=='True')) for r in rows if r['arm']=='B']
def boundaries():
    saved=[]
    def capture(name,rs):
        saved.extend(dict(x,arm='K') for x in rs if x['arm']=='T')
    with patch.object(focus,'load',lambda a:store.load('K' if a=='T' else a)),patch.object(focus,'write',capture):
        focus.boundary()
    return saved
def payments():
    m=store.load('K')
    rows=csv.DictReader((HERE.parent/'challenge.csv').open())
    return [dict(arm='K',**challenge.once(m,r['problem'])) for r in rows if r['arm']=='B']
def replay(name):
    if name=='width':return width_panel()
    if name=='selection':return boundaries()
    if name=='challenge':return payments()
    return drivers[name]('K')
drivers={'transfer':fresh.run,'focus':focus.group,'products':products.group,'pressure':pressure.group,
         'stores':store.grid,'schedules':fresh.sequence,'approval-stores':consent.run_arm}
if __name__=='__main__':
    names=[*drivers,'challenge','width','selection']
    with ProcessPoolExecutor(3) as pool:
        results=dict(zip(names,pool.map(replay,names)))
    output={k:[{a:str(b) for a,b in x.items()} for x in v] for k,v in results.items()}
    for name,rows in output.items():
        prev=[r for r in csv.DictReader((HERE.parent/(name+'.csv')).open()) if r['arm']=='T']
        print(name,len(rows),'changed vs T',sum(dict(x,arm='T')!=y for x,y in zip(rows,prev)),flush=True)
    (HERE/'panels.json.xz').write_bytes(lzma.compress(json.dumps(output,sort_keys=True).encode()))
