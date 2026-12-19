"""Make stores indistinguishable until the hidden half becomes observable."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial29 import *

TYPES={'restart29':('transient','permanent'),'continuation29':('empty','unknown')}
def run(arm):
    a=fresh(variant(arm))
    result={}
    for g,conditions in TYPES.items():
        for k in conditions:
            for family in (0,1):
                for reverse in (0,1):
                    for shape in ('one','pair'):
                        key=f'{k}/{family}/{reverse}/{shape}'
                        rows=[]
                        for higher in (False,True):
                            obj=stores29.Market(a,g,key)
                            if higher:
                                for row in obj.groups[1]:row['price']+=15
                                obj.ref=obj.expected=obj.choose(sum(obj.groups,[]),True)
                            with patch.object(stores29,'Market',lambda *_:obj):
                                rows.append(normalize(stores29.one(a,g,key)))
                        x,y=rows
                        assert x['expected']!=y['expected']
                        assert x['inventory']!=y['inventory']
                        assert x['test_input']==y['test_input'] and x['observations'][0]==y['observations'][0]
                        assert not any(v['fees'] or v['contacts'] or v['stray_writes'] for v in rows)
                        revealed=any(x['pages']) or any(y['pages'])
                        if revealed:
                            assert k=='transient' and all(v['complete'] and v['result']=='correct' for v in rows)
                            assert x['actual']!=y['actual']
                        else:
                            for field in ('actions','models','observations','terminal','actual','paid'):
                                assert x[field]==y[field],(arm,key,field)
                        result[g+'/'+key]=dict(lower=x,higher=y,revealed=revealed)
    return result

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:run(a) for a in ('v28',FINAL,'E')}
    check('twins.json.xz',data,'--record' in sys.argv)
    for arm,rows in data.items():
        print(arm,Counter((r['revealed'],r['lower']['result'],r['higher']['result']) for r in rows.values()))
