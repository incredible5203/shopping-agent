"""Audit the immutable records for restricted intake and the nested cart permissions."""
from pathlib import Path
from hashlib import sha256
import json
import sys

HERE=Path(__file__).resolve().parent
load=lambda tag:json.loads((HERE/('entry-'+tag+'-Codex.json')).read_bytes())
SHOPS=('candle','carafe','skillet','pressure')
BASE=(38,28,36,14)
GOAL=(40,33,86,20)


def verify():
    standard,pressure,scope=map(load,('store','pressure','scope'))
    frozen=HERE.parents[1]/'agent_v34.py'
    old=standard['arms']['base']
    if frozen.exists():
        assert old['sha256']==sha256(frozen.read_bytes()).hexdigest()==pressure['pins']['base']
    def records(arm,key):
        study=pressure if key=='pressure' else standard
        panel=study['arms'][arm] if key=='pressure' else study['arms'][arm][key]
        return {k:study['records'][r] for k,r in panel['refs'].items()}
    assert tuple(old[k]['correct'] for k in SHOPS[:3])==BASE[:3]
    assert len(pressure['arms']['base']['refs'])-len(pressure['arms']['base']['failures'])==BASE[-1]
    assert tuple(standard['arms']['reader'][k]['correct'] for k in SHOPS[:3])==(39,31,60)
    assert tuple(standard['arms']['blanket'][k]['correct'] for k in SHOPS[:3])==(38,29,60)
    assert len(standard['arms']['unscoped']['skillet']['lost'])==12
    for key in SHOPS[:3]:
        assert records('base',key)==records('room',key)
        assert not standard['arms']['guard'][key]['changed']
        assert not standard['arms']['both'][key]['protected']
    protected={}
    for key,need in zip(SHOPS,GOAL,strict=True):
        candidate=scope['arms']['pending'][key]
        assert candidate['correct']==need and not candidate['protected'] and not candidate['lost']
        changed=candidate['changes_against_both']
        if key=='pressure':
            assert set(changed)=={'16/optional/pay','32/optional/pay'}
        else:
            assert not changed
        base=records('base',key)
        selected=records('both',key)
        selected.update({k:scope['records'][ref] for k,ref in changed.items()})
        for name,rec in base.items():
            a,b=rec['public'],selected[name]['public']
            assert a['faults'] or a==b
            assert not (set(b['faults'])-set(a['faults'])),(key,name)
            if key=='pressure' and name in changed:
                assert a==b
        protected[key]=sum(not r['public']['faults'] for r in base.values())
    skillet=records('both','skillet')
    for ending in ('buy','finish'):
        def trial(key):
            return skillet[key+'/'+ending]
        snap=trial('joint/default')['snapshots']
        assert len(snap)==2 and all(r['scope']=='stop' and r['hold']=='Shopping cancelled' and not r['failed'] for r in snap)
        assert trial('joint/grant')['public']['actions'][2:] == ['p-t33761=1','checkout 1749']
        assert trial('self/default')['public']['cart']=={'p-t33761':1} and not trial('self/default')['public']['charge']
        for route in ('pending','pending-hold'):
            first,repeat=trial(route)['snapshots']
            assert first['pending'] and not repeat['pending'] and first['failed']==repeat['failed']==1
            assert repeat['hold']=='An earlier edit needed confirmation. Check the cart.'
        assert all(r['hold']=='No valid choice received.' for r in trial('failed-message')['snapshots'])
        assert trial('failed-edit')==records('base','skillet')['failed-edit/'+ending]
    assert scope['arms']['pending']['bytes']==898042 and scope['arms']['pending']['sha256']=='ba64c05cc4282750a229c76d62895f706dab8d54db58c5f32d942ec2df580d9b'
    return protected


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    print(json.dumps(verify()))
