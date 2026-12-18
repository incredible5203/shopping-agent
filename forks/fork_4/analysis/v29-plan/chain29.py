"""Verify the read chain independently at the buffering boundary, with public actions before and after it."""
from pathlib import Path
from unittest.mock import patch
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stores29 as t
from matrix29 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
import dispatch27 as d
def measure(a):
    keep=a._EnvLane.keep_group
    def inject(q,data,seen,group):
        if q.grouped+1==index:
            if flaw=='metadata':data['source']='mirror'
            if flaw=='type':data['step']=str(data['step'])
            if flaw=='replay':data['replayed']=True
            if flaw=='implicit':data.pop('replayed')
            if flaw=='identity':seen[0]['id']='not-the-requested-article'
        return keep(q,data,seen,group)
    rows={}
    with patch.object(a._EnvLane,'keep_group',inject):
        for index in (1,2):
            for flaw in ('metadata','type','replay','implicit','identity','clean'):
                for fit in ('match','conflict','omitted'):
                    for event in ('clean','no_preference_stamp','veto'):
                        k=f'{index}/{flaw}/{fit}/{event}'
                        rows[k]=t.purchase(a,d,'twice',fit,event)
    return rows
def run():
    report={}
    for code in ('base','R','RL',ARM):
        a=d.h.load(v.write(code))
        data=measure(a)
        if code=='base':base=data
        report[code]=dict(sha256=a.source_digest,n=len(data),invalid_markers=[k for k,r in data.items()
            if k.split('/')[1]!='clean' and r['marker']==2],wrong=sum(r['wrong'] for r in data.values()),
            changed_wire=[k for k,r in data.items() if r['wire']!=base[k]['wire']],
            changes={k:r for k,r in data.items() if r!=base[k]})
        if code=='base':report[code]['rows']=base
    return report
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
