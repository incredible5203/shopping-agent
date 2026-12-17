"""Verify the built bytes, independent inputs and recorded results. The only import of agent code is offline."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
sys.path.insert(0, str(HERE))
import neutral

SOURCE = 'dad7be463dd4cbbce62e874c2f8a81ac3b58e018'
PIN = '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'
FIXTURES = {
    'lifecycle': '3d5669c91cc6c1681344b0bb7f3ad452a73f29bc97ef847481211c5df0715bd6',
    'independent/fresh': '752036178f7345934539a8ba48927083edd828216cdc2919f9b8673d91c54c70',
    'independent/holdout': 'b35f6c2e64eb43f3f478a96bbfd6370745cfb12c12e44d3c8b792856160233ce',
    'independent/signoff': 'd30e0ee7c0a00348548d1f17a349a7d26f2a5035cb1bdbe46559afe5eb868a38',
    'scope': 'da473c68af6c131c0754186b2a3df01781aa15e70ec8881ccee96c0b43e0681f',
}


def report(name):
    return json.loads((HERE/'out'/(name+'.json')).read_bytes())


def fixture_checks():
    for path, digest in FIXTURES.items():
        name = Path(path).name
        assert sha256((HERE/(path+'.py')).read_bytes()).hexdigest() == digest
        for suffix, pin in (('-v1', neutral.PIN), ('', PIN)):
            data = report(name+suffix)
            assert data['sha256'] == pin and data['fixture_sha256'] == digest
            if 'summary' in data:
                assert data['summary'].keys() == data['rows'].keys()
                for key, summary in data['summary'].items():
                    rows = data['rows'][key]
                    assert summary['cases'] == len(rows) and summary['passed'] == sum(r['ok'] for r in rows)
                    assert not summary['protocol_failures']
                    if pin == PIN:
                        assert all(r['ok'] and r['protocol'] for r in rows)
            else:
                assert data['cases'] == len(data['rows']) and data['passed'] == sum(r['ok'] for r in data['rows'])
                if pin == PIN:
                    assert data['passed'] == data['cases']
    assert report('fresh-first')['summary']['limit_3']['missed'] == ['grant_now']
    assert report('fresh-first')['summary']['pair']['unsafe'] == ['drop_one']
    assert report('holdout-first')['summary']['single']['unsafe'] == ['new_total']
    assert report('holdout-first')['summary']['pair']['unsafe'] == ['remove_line','withdraw_all']


def verify():
    assert __debug__
    artifact = FORK/'dist/agent.py'
    raw = artifact.read_bytes()
    assert len(raw) < 900000 and sha256(raw).hexdigest() == PIN
    assert raw == (FORK/'agent.py').read_bytes() == subprocess.check_output(
        ['git','show',SOURCE+':forks/fork_4/agent.py'],cwd=FORK)
    static = report('originality')
    assert static['static_checks_pass'] and static['sha256'] == PIN
    assert static['reference_sha256'] == sha256((FORK/'agent_v0.py').read_bytes()).hexdigest()
    assert static['team']['unique_unexplained_matches'] == 0
    build = report('build')
    assert build['ok'] and build['artifact_sha256'] == PIN and build['artifact_bytes'] == len(raw)
    a, stages = report('neutral'), report('stages')
    assert a['expanded_ast_equal'] and not a['annotation_errors']
    assert a['sha256'] == stages['A']['sha256'] and stages['ABCD']['sha256'] == PIN
    assert stages['A']['exact_fast_rows'] and len(stages['A']['identical_suites']) == 9
    paired = report('paired')
    assert paired['sha256'] == PIN and paired['v1_sha256'] == neutral.PIN and paired['passed']
    assert len(paired['guards']['suites']) == 9 and not paired['failures']
    assert len(paired['fast']['panels']) == 11
    for name, row in paired['fast']['panels'].items():
        assert not row['lost'] and not row['unsafe'] and not row.get('unretained_trial_gains')
        assert all(row[k] == v for k,v in stages['ABCD']['panels'][name].items())
    calls = report('execution')
    assert calls['sha256'] == PIN and calls['A_sha256'] == a['sha256']
    assert not calls['added_without_call'] and not calls['decision_changes_without_line_hit']
    assert calls['groups']['after_A']['observed_in_main'] == calls['groups']['after_A']['total']
    assert not any(calls['checks'][k] for k in ('lifecycle','order_rows','order_controls'))
    assert all(r['ok'] for r in calls['checks']['late']['candidate'].values())
    fixture_checks()
    neutral.WORK.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=neutral.WORK) as tmp:
        old = Path(tmp)/'old.py'
        old.write_text(neutral.original())
        before = neutral.annotations(neutral.load(old))
        assert before == neutral.annotations(neutral.load(artifact))
        assert len(before) == a['annotations_compared']
    print('Verified v2', PIN, len(raw), 'bytes,', len(before), 'matching type-hint tables')


if __name__ == '__main__':
    verify()
