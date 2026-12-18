"""Locate every changed action in the old payment panel, including the timed subset."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy20 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v10-plan'))
import probes as p


def run():
    report={}
    with patch.object(p,'v',v):
        for code in ('base',ARM):
            rows=p.measure(code)
            if code=='base':
                before=rows
            timed=[]
            changed={}
            for key,r in rows.items():
                group,rule,answer,limit,notice,shape=key
                if answer=='standard' and (group=='missing' and limit==8 or group=='refresh' and shape=='same'):
                    timed.append(r)
                b=before[key]
                if r==b:
                    continue
                assert rule=='block' and (group,notice) in (('missing','text'),('quoted','foreign'))
                assert r['wire'][:3]==b['wire'][:3] and r['attempted']==b['attempted']==[]
                assert r['calls']==b['calls'] and r['finished'] and b['finished']
                assert [w['name'] for w in b['wire'][3:]]==['pay_now']
                assert [w['name'] for w in r['wire'][3:]]==['skip_sale']
                changed['/'.join(map(str,key))]=dict(before=b,after=r)
            assert len(timed)==21
            report[code]=dict(digest=p.d.digest(list(rows.values())),timed=p.d.digest(timed),changed=changed,
                              sha256=v.c.info(v.variant(code))['sha256'])
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
