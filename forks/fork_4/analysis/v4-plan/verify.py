"""Reconstruct every matrix hash, cross-check stored observations and test the structural proof."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import evaluate as e


def read(name):
    return json.loads((e.HERE/(name+'.json')).read_bytes())


def check():
    assert __debug__
    arms={}
    for file,names in [('screen',e.ARMS),('alternatives',e.FINAL),('direct',e.DIRECT),('paired',e.PAIRED)]:
        summary=read(file)
        rows=summary['arms']
        assert set(names)==rows.keys()
        for name,data in rows.items():
            body=e.trial(name).encode()
            assert data['sha256']==sha256(body).hexdigest() and data['bytes']==len(body)
            assert data['size_ok']==(len(body)<900000)
            if name in arms:
                assert data==arms[name],name
            arms[name]=data
            assert not data['changed_suites'] and not data['extras_changed']
            changed=[(r['panel'],r['index']) for r in data['changed_rows']]
            expect=[('cad_seeded',6),('challenge',53),('challenge',54)] if set(name)&set('AGJ') else []
            assert sorted(changed)==expect and all(not r['v3']['ok'] and r['trial']['ok'] for r in data['changed_rows'])
            totals=[sum(r[k] for r in data['panels'].values()) for k in ('rows','passed','ungraded','requests')]
            assert totals==([523,494,12,2376] if expect else [523,491,12,2378])
        replay=read(file+'-replay')
        for name,run in replay.items():
            assert run['sha256']==arms[name]['sha256']
            assert (run['episodes'],run['exact_credited'])==(74,44)
            assert not any(row['credit'] for row in run['changed'])
            if run['changed']:
                assert run['exact']==64 and len(run['changed'])==1 and run['changed'][0]['cell']=='KE6'
            else:
                assert run['digest']==replay['v3']['digest'] and run['exact']==65
    for name in ('D','DJ'):
        shared=e.trial(name)
        original=e.trial(name[1:] or 'v3')
        counts=arms[name]['neutral']['counts']
        assert counts=={'cheapest':19,'per_item':15}
        assert e.space.prove(original,shared,counts)
        bad=shared.replace("return self.brief.get('budget_scope') == 'each'",
                           "return self.brief.get('budget_scope') != 'each'",1)
        assert not e.space.prove(original,bad,counts)
    for scan,name in [('minimal','MG'),('rejected','WUG'),('direct','WKG'),('paired','DJ')]:
        r=read('static-'+scan)
        assert r['sha256']==arms[name]['sha256'] and r['static_checks_pass']
        assert not r['team']['unique_unexplained_matches']
    for name,r in read('space-screen').items():
        if name in arms:
            assert r['sha256']==arms[name]['sha256']
        else:
            body=e.space.factor(e.control(),15 if name=='V15' else 18,() if name=='V15' else e.OMIT[:2])[0]
            assert r['sha256']==sha256(body.encode()).hexdigest() and not r['static_checks_pass']
    joint=read('integrated')
    for section in ('events','comparison'):
        for name,row in joint[section].items():
            assert row['sha256']==arms[name]['sha256']
    assert not joint['events']['DJ']['losses'] and len(joint['events']['VRA']['losses'])==33
    assert len(read('stock/scope')['WKG']['losses'])==3
    assert len(read('search/results')['arms']['H']['losses'])==8
    for trial in ('approval/confirmed','approval/pairing'):
        assert read(trial)['DJ']['sha256']==e.PAIRED_SHA
    assert not read('approval/pairing')['DJ']['unsafe']
    duty=read('independent/duties')
    for group in (duty,duty['separate_followup']):
        arm=group['arms']['DJ']
        assert arm['sha256']==e.PAIRED_SHA and arm['overall']['preservation']=='pass'
    interface=read('independent/interfaces')['candidates']['DJ']
    assert interface['sha256']==e.PAIRED_SHA
    for group in ('earlier','fresh'):
        totals=interface[group]['totals']
        assert not totals['losses'] and not totals['changed_v3_pass']
    before,after=map(read,('independent/approval','independent/paired'))
    assert before['input_sha256']==after['input_sha256']
    assert before['distinct_inputs']['mg_unauthorized']==1 and after['distinct_inputs']['dj_unauthorized']==0
    assert after['sha256']['DJ']==e.PAIRED_SHA
    transfer=read('independent/transfer')
    assert transfer['candidate_sha256']==e.PAIRED_SHA and transfer['aggregate']['verdict']=='pass'
    assert joint['comparison']['DJ']['choice']==joint['comparison']['MG']['choice']
    assert not joint['comparison']['DJ']['search']['changed']
    print(len(arms),'distinct variants reproduced. DJ',arms['DJ']['bytes'],e.PAIRED_SHA)


if __name__=='__main__':
    check()
