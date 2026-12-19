"""Test the effect of extending a free restart across an approval boundary."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial29 import *

def run(arm):
    source=variant(FINAL if arm=='extended' else arm)
    if arm=='extended':
        source=source.replace("near and not self.process and not self.rushed()","near and not self.rushed()")
        assert source!=variant(FINAL)
    a=fresh(source)
    result={}
    for mode in ('approval','denied','cancel'):
        for k in ('transient','permanent','renewal','drift'):
            for shape in ('one','pair'):
                for higher in (False,True):
                    key=f'{mode}/0/0/{shape}'
                    obj=stores29.Market(a,'restart29',key)
                    obj.case=k
                    if higher:
                        for row in obj.groups[1]:row['price']+=15
                        obj.ref=obj.choose(sum(obj.groups,[]),True)
                        obj.expected={} if obj.declined else obj.ref
                    with patch.object(stores29,'Market',lambda *_:obj):
                        row=normalize(stores29.one(a,'restart29',key))
                    assert not row['fees'] and not row['stray_writes']
                    assert len(row['terminal'])==1 and row['steps']<=row['limit']
                    assert not obj.declined or not row['actual']
                    result[f'{mode}/{k}/{shape}/{int(higher)}']=row
    return result

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:run(a) for a in ('v28',FINAL,'extended')}
    assert data['v28']==data[FINAL]
    check('limits.json.xz',data,'--record' in sys.argv)
    for arm,rows in data.items():
        print(arm,Counter((r['result'],bool(r['bad_contact'])) for r in rows.values()))
    print(Counter((k.split('/')[1],r['result'],data['extended'][k]['result']) for k,r in data[FINAL].items()))
