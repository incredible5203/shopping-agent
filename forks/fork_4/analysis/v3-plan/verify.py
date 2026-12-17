"""Verify the stored planning evidence and reconstruct every matrix arm from the frozen source."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import matrix
import views
import room


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def check_matrices():
    docs={name:read(name) for name in ('selected','core','rejected-stock','rejected-q')}
    main=docs['selected']
    baseline=main['arms']['v2']
    assert len(baseline['suite_hashes'])==9
    assert len(main['arms'])==16 and len({frozenset(k) for k in main['arms']})==16
    assert all(v['suite_hashes']==baseline['suite_hashes'] for v in main['arms'].values())
    panels=main['reference_panels']
    assert len(panels)==21
    assert [sum(p[k] for p in panels.values()) for k in ('rows','passed','ungraded','requests')]==[523,491,12,2378]
    for label,doc in docs.items():
        assert doc['snapshot']==matrix.SNAPSHOT and doc['freeze']==matrix.FREEZE
        assert doc['control']==room.PIN and doc['v0']==matrix.V0
        for field in ('fixture_hash','reference_panels','reference_extras','reference_suites'):
            assert doc[field]==main[field]
        depth=doc['depth']
        for name,row in doc['arms'].items():
            src=matrix.trial(name,depth)
            assert sha256(src.encode()).hexdigest()==row['sha256'], (label,name)
            assert len(src.encode())==row['bytes'] and row['size_ok']==(row['bytes']<900000)
            assert row['panels']==baseline['panels'] and not any(row[k] for k in ('changed_rows','extra_changed','changed_suites'))
            if row['suite_hashes'] is not None:
                assert row['suite_hashes']==baseline['suite_hashes']
            if row['neutral']:
                unshared=matrix.trial(name[1:] or 'v2',depth)
                method=views if name[0]=='V' else room
                info=row['neutral']
                assert info['expanded_equal'] and len(unshared.encode())==info['unshared_bytes']
                assert method.prove(unshared,src,info['counts'])
    early=views.factor(matrix.trial('EPTC',9),9,early=True)[0]
    for label,src,count in [('static',matrix.trial('VEPC',1),0),
                            ('rejected-q-static',matrix.trial('VEPQC',8),0),
                            ('rejected-views-static',early,5),
                            ('rejected-core-static',matrix.trial('REPC',1),11),
                            ('rejected-stock-static',matrix.trial('REPSC',7),18)]:
        row=read(label)
        assert row['reference_sha256']==matrix.V0 and row['sha256']==sha256(src.encode()).hexdigest()
        assert len(src.encode())==row['bytes'] and row['team']['unique_unexplained_matches']==count
        assert row['static_checks_pass']==(count==0)
    return main['arms']


def check_records(name,digest,changed,exact):
    episodes=[json.loads(line) for line in (HERE.parent/'v2-eval/episodes.jsonl').read_text().splitlines()]
    audit={(r['cell'],r['task']):r for r in episodes if r['version']=='v2'}
    assert sum(r['correct'] for r in episodes if r['version']=='v0')==47
    data=read(name)
    assert data['pins']==[room.PIN,digest]
    assert len(data['rows'])==len(audit)==74 and sum(r['correct'] for r in audit.values())==44
    assert data['exact']==dict(control=70,trial=exact)
    assert data['changed']==changed==sum(r['control']!=r['trial'] for r in data['rows'])
    completed=dict(control=0,trial=0)
    for r in data['rows']:
        e=audit.pop((r['cell'],r['task']))
        assert r['logged']==dict(actions=e['actions'],models=e['calls'],terminal=e['ending'],
                                 original_credit=e['correct'],stock_conflict=e['sold_out_purchased'])
        if e['correct']:
            assert r['control']==r['trial'] and r['trial']['stop'] is None
        for key in completed:
            out=r[key]
            if not out['stop']:
                assert out['actions']==e['actions'] and out['models']==e['calls']
                assert out['terminal']=={'ordered':'order','declined':'decline'}[e['ending']]
                assert out['usd']==float(e['usd'])
                completed[key]+=1
            else:
                assert out['terminal'] is None and not e['correct']
    assert completed==data['exact'] and not audit
    return data['rows']


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    assert sys.argv[1:] in ([],['--live'])
    matrix.check_pins(live=bool(sys.argv[1:]))
    arms=check_matrices()
    digest=arms['VEPC']['sha256']
    assert arms['VEPC']['bytes']==899314
    rows=check_records('prefixes',digest,8,65)
    check_records('rejected-q-prefixes',read('rejected-q-static')['sha256'],9,64)
    check_records('stock/recordings',read('stock/controls')['arms']['scoped']['sha256'],1,69)
    paths=read('pathways')
    assert {k:len(v['changed']) for k,v in paths.items()}==dict(V=0,E=4,P=2,C=5,VEPC=8)
    assert len(paths['VEPC']['lines'])==7
    for key,summary in paths.items():
        assert arms[key]['sha256']==summary['sha256'] and summary['episodes']==74
        diff={(r['cell'],r['task']):r['prefix'] for r in summary['changed']}
        runs=[]
        for r in rows:
            out=diff.pop((r['cell'],r['task']),r['control'])
            if key=='V' or r['logged']['original_credit']:
                assert out==r['control']
            if key=='VEPC':
                assert out==r['trial']
            runs.append(out)
        assert not diff and matrix.fingerprint(runs)==summary['digest']
    joint=read('joint')
    assert digest==joint['sha256']==read('cart-integrated')['arms']['integrated']['sha256']
    assert read('cart-integrated')['arms']['integrated']['changes']==read('cart/result')['arms']['EP']['changes']
    assert joint['choice']==read('rejected-q-joint')['choice']
    assert joint['stock']['trial']['passed']==50 and not joint['stock']['trial']['losses']
    challenge=read('stock/challenge')
    assert challenge['VEPC']['sha256']==digest and not challenge['VEPC']['rows']
    assert len(challenge['VEPQC']['losses'])==4 and challenge['affirmative']['losses']==['corrected']
    assert challenge['VEPQC']['sha256']==read('rejected-q-joint')['sha256']
    ranking=read('ranking')
    assert len(ranking['singles'])==60 and ranking['summary']['v2']['reproduced']==59
    for name,panel in ranking['seeded'].items():
        assert len(panel)==24 and sum(x['correct'] for x in panel)==ranking['summary'][name]['passed']
    print('Verified four matrices, static identities, targeted reports and recording boundaries.')
    print('VEPC',digest,'899314 bytes. Stock retry unresolved. Release held.')


if __name__=='__main__':
    main()
