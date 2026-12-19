"""Hold the repeated payment proposal fixed and change only the supplied action limit."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial21 import *

def run(code):
    a=ex.load(code)
    data={}
    class Short(products20.Shop):
        def __init__(self,*args):
            super().__init__(*args)
            self.view['max_steps']=cap
    with patch.object(products20,'Shop',Short):
        for cap in (4,6,9,16):
            for family in ('table','parts'):
                for group in ('shared','mixed'):
                    for case in ('named','opposite','one','pending'):
                        row=products20.one(a,family,group,case)
                        assert row['steps']<=cap
                        data[f'{cap}/{group}/{family}/{case}']=row
    return normalize(data)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        rows=run(variant(arm))
        dest='data/'+arm+'/pressure.json.xz'
        if '--record' in sys.argv:save(dest,rows)
        assert read(dest)==rows
        d=study(old('pressure'),rows)
        print(arm,d['after'],d['loss'],d['new_bad'],flush=True)
