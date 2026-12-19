"""Check both sides of the price-order window against an independent continuation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial28 import *

def study(arm):
    a=fresh(variant(arm))
    rows={}
    for margin in (6,7,8):
        for kind in ('cheaper','sorted','stock','stale','empty','duplicate','changed','partial','first'):
            for shape in ('one','pair'):
                label=f'{kind}/1/1/{shape}'
                obj=cases28.Market(a,'rank28',label)
                obj.view['max_steps']=len(obj.wanted)+margin
                obj.input_before=sha(encode(normalize([obj.view,obj.brief])).encode())
                with patch.object(cases28,'Market',lambda *_:obj):
                    rows[f'{margin}/{kind}/{shape}']=cases28.one(a,'rank28',label)
    return normalize(rows)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:study(a) for a in ('v27',FINAL)}
    check('margin.json.xz',data,'--record' in sys.argv)
    for k,r in data['v27'].items():
        v=data[FINAL][k]
        assert r['input']==v['input'] and r['expected']==v['expected']
        if r['result']!=v['result']:print(k,r['result'],v['result'])
        assert not v['fees'] and not v['contacts'] and not v['stray_writes']
    print('Totals', {a:Counter(r['result'] for r in d.values()) for a,d in data.items()})
