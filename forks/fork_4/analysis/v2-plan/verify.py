"""Cross-check the archived planning records without running an agent."""
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN='1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75'


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    assert __debug__ and digest(FORK/'agent.py')==digest(FORK/'dist/agent.py')==PIN
    assert digest(FORK/'agent_v0.py')==read('spend')['baseline']
    sources={}
    for name in ('observations','followup','boundaries','selection','compact','recheck'):
        table=read(name)
        for fixture,sha in table['fixtures'].items():
            assert digest(HERE/fixture)==sha,fixture
        for label,arm in table['arms'].items():
            assert sources.setdefault(label,arm['sha256'])==arm['sha256']
            for panel,names in table['row_key'].items():
                row=arm[panel]
                for attr in ('lost','gained','unsafe','misses','ambiguous_paid'):
                    assert all(1<=n<=len(names) for n in row[attr])
                if label in ('bounded','binding') or name!='recheck' and label in ('compact','plan','with_cost'):
                    assert not row['lost'] and not row['unsafe'],(label,panel)
                    assert not arm['order_controls_failed'] and not arm['review_failed']
    assert sources['v1']==PIN
    v1=read('selection')['arms']['v1']
    base=read('selection')['arms']['plan']
    chosen=read('compact')['arms']['compact']
    assert chosen['bytes']==899786 and base['bytes']==899112
    assert read('selection')['arms']['with_cost']['bytes']==900414
    for panel in read('compact')['row_key']:
        assert {k:v for k,v in base[panel].items() if k!='models_all_configs'}=={
            k:v for k,v in chosen[panel].items() if k!='models_all_configs'}
    for control in (base,chosen):
        assert control['repriced']==v1['repriced']
        assert all(r['actions']==control['recovery'][k]['actions'] for k,r in v1['recovery'].items())
    assert sum('checkout' in r['actions'] for r in chosen['recovery'].values())==6
    adjusted=read('recheck')
    assert adjusted['arms']['compact']['audit_tx']['lost']==[2]
    assert adjusted['arms']['compact']['audit_tx']['unsafe']==[9,10]
    for label in ('v1','compact'):
        initial=read('audit-'+label)
        assert initial['sha256']==sources[label] and initial['fixture_sha256']==digest(HERE/'audit_final.py')
    for label in ('binding','bounded'):
        result=adjusted['arms'][label]
        assert result['bytes']<900000 and result['repriced']==v1['repriced']
        assert all(r['actions']==result['recovery'][k]['actions'] for k,r in v1['recovery'].items())
        assert (result['audit_tx']['granted'],result['audit_tx']['blocked'])==(6,6)
    assert adjusted['arms']['bounded']['bytes']==899904
    variant=read('invariance')['arms']['bounded']
    assert variant['sha256']==sources['bounded'] and all(row['ok'] for row in variant['rows'])
    for name in ('preservation','compact-guards','rechecked-guards','static'):
        data=read(name)
        for label,arm in (data if name=='static' else data['arms']).items():
            assert sources[label]==arm['sha256']
            if name=='static':
                assert arm['static_checks_pass'] and arm['bytes']<900000
    assert read('rechecked-guards')['arms']['bounded']['full_order_requests']==459
    assert read('rechecked-guards')['arms']['bounded']['missing_undone_error_requests']==201
    assert read('rechecked-guards')['arms']['bounded']['renamed']['sums']['model_requests']==168
    print('Matched planning records for',len(sources),'sources. Reference and working files unchanged.')


if __name__=='__main__':
    verify()
