"""One action left with a required customer step, and unlabelled cheap items."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial22 import *
import exercise5

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    last={}
    for arm in ('v21','R','TIFAR','TIFAL','TIFALN'):
        last[arm]=normalize(exercise5.d.run(ex.load(variant(arm)),'end/one-step'))
    assert last['v21']==last['TIFAL']==last['TIFALN'] and last['TIFAR']==last['R']
    assert last['v21']['requests']==6 and last['R']['requests']==3
    for v in last.values():
        assert not v['terminal'] and not v['end'] and v['actions']==last['v21']['actions']
    check('notice.json',last,'--record' in sys.argv)
    for arm in ('v21','SIFAR','TIFAR','TIFAL','TIFALN'):
        obs=shelves22.overlap(variant(arm))
        check('data/'+arm+'/overlap.json.xz',obs,'--record' in sys.argv)
        print(arm,shelves22.latent(shelves22.ground(old('overlap')),shelves22.ground(obs)),flush=True)
