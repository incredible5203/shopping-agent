"""Cross the lookup description with a one-line partial reservation and changed stock or price."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial21 import *

def run(code):
    a=ex.load(code)
    data={}
    for term,suffix in (('normal',''),('price',fee21.BILLED['prefix']),('zero',fee21.FREE['zero'])):
        class Shop(locks21.Trial):
            def __init__(self,a,label):
                super().__init__(a,label)
                self.view['query']='Do not use any paid lookup. '+self.view['query']
                fn=next(t['function'] for t in self.view['tools'] if t['function']['name']=='offer')
                fn['description']=(fn['description']+' '+suffix).strip()
        with patch.object(locks21,'Trial',Shop):
            for lane in refresh20.LANES:
                for kind in ('stock','price','both'):
                    for delta in ('same','sold','priced'):
                        key='/'.join([lane,kind,'post',delta])
                        row=locks21.entry(a,key)
                        if term=='price' and row['attempts']:row['result']='charged'
                        data[term+'/'+key]=row
    return normalize(data)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        rows=run(variant(arm))
        dest='data/'+arm+'/contact.json.xz'
        if '--record' in sys.argv:save(dest,rows)
        assert read(dest)==rows
        print(arm,study(old('contact'),rows)['after'],flush=True)
