"""Separate a contradictory grant from the earlier fixture's replay-only stress flag."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
HERE=Path(__file__).resolve().parent
PUBLIC=HERE.parents[5]/'public/oro'
PINS={'subnet/validator/session_registry.py':'f999478607369bbdaef7e976044c05884bb71f3d7d2d5e741df66dd389a97996',
      'subnet/tests/validator/test_session_registry.py':'70d07f887323f32650f486b9d852f6764776dd0dc81a294130ffde697834110b',
      'docs/miner-guide.md':'a0e95697f99fea3f11226a3b14daa5266ad15fecc259b30fd7c377a9ceebb827'}

def classify(name,rows):
    groups=Counter()
    for k,r in rows.items():
        tag=k.split('/')[-1 if name=='duties' else 1]
        conflict=tag in ('conflict','mixed','reverse')
        groups.update(n=1,adverse_fixture=r['wrong'],conflict_bought=conflict and r['bought'],
                      replay_only=tag=='stale' and r['bought'],conflict_blocked=conflict and not r['bought'],
                      supported=r['valid'],ended=r['done'])
        assert r['wrong']==bool((conflict or tag=='stale') and r['bought'])
    return groups

def run(live=False):
    if live:
        for name,pin in PINS.items():
            assert sha256((PUBLIC/name).read_bytes()).hexdigest()==pin
    result={}
    for name in ('duties','authorization'):
        data=json.loads((HERE/'out'/('new-'+name+'.json')).read_bytes())
        groups={label:classify(name,d['rows']) for label,d in data.items()}
        assert groups['base']==groups['source']==groups['distribution']
        result[name]=groups['source']
    assert [result[k]['conflict_bought'] for k in result]==[18,8]
    assert [result[k]['replay_only'] for k in result]==[18,4]
    return dict(pins=PINS,groups=result)

if __name__=='__main__':print(json.dumps(run(True),sort_keys=True,indent=2))
