"""Verify the isolated generation, comparisons and forward controls. Export the decision record."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PARENT = HERE.parent/'v9-build/out'
RECOVERY = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'
REPAIR = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
V9 = '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
PIN = '08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary(values):
    return {k:sum(r[k] for r in values) for k in values[0]}


def regression(folder, kind):
    run = Path((folder/(kind+'.log')).read_text().splitlines()[0])
    assert read(run/'result.json')['complete']
    record = read(run/(kind+'.json'))
    assert record['sha256'] == digest(folder/'agent.py')
    return record


def compare(first, last):
    rows = {}
    for group in ('CE','KL'):
        a, b = first['groups'][group],last['groups'][group]
        assert [x['id'] for x in a] == [x['id'] for x in b]
        differences = []
        states = Counter()
        for x,y in zip(a,b):
            assert x['stop']==y['stop'] and x['matched']==y['matched']
            assert x['correct']==y['correct'] and not y.get('repurchased')
            states[str(y['correct'])] += 1
            if x['trace'] == y['trace']:
                continue
            if x['actions'][:-1]!=y['actions'][:-1]:
                assert x['actions'][:-2]==y['actions'][:-1] and x['actions'][-1]==y['actions'][-1]
                assert x['orders']==y['orders']==0 and x['correct'] is False
                differences.append(dict(id=x['id'],prior=x['actions'][-2:],after=y['actions'][-1:]))
                continue
            u,v = x['actions'][-1],y['actions'][-1]
            assert u['name']==v['name'] and u['args'].keys()==v['args'].keys()
            changes = [k for k in u['args'] if u['args'][k]!=v['args'][k]]
            assert changes == ['NoteNote'] and x['ending']['orders']==y['ending']['orders']==[]
            differences.append(dict(id=x['id'],prior=u,after=v))
        rows[group] = dict(retained=states['True'],failed=states['False'],unscored=states['None'],
                           differences=differences)
    return rows


def ordinary(data):
    counts = Counter()
    for row in data['changes']:
        assert row['stop'] is None and row['candidate_correct']==row['correct']
        a,b = row['native_end'],row['candidate_end']
        if not a['orders']:
            assert not b['orders'] and a['parts']==b['parts']
            assert a['declines'][0]['step']==b['declines'][0]['step']
            counts['decline_text']+=1
        elif not b['orders']:
            assert not row['correct'] and b['declines'] and data['target']['safe_target']
            counts['prior_excess_cart_declined']+=1
        else:
            assert len(a['orders'])==len(b['orders'])==1
            for key in ('lines','charged'):
                assert a['orders'][0][key]==b['orders'][0][key]
            assert [v['name'] for v in row['native_suffix'][1:]]==[v['name'] for v in row['candidate_suffix']]
            counts['one_fewer_read']+=1
    return dict(counts)


def public(folder):
    totals = Counter()
    files = {}
    for name in ('probe','verify','recheck','final_probe','sanity'):
        log = folder/(name+'.log')
        *rows, footer = [json.loads(x) for x in log.read_text().splitlines()]
        assert footer['sha256']==PIN
        files[name] = dict(counts=footer['counts'],sha256=digest(log))
        for row in rows:
            assert row['result'] in ('pass','fail')
            if row['result']=='fail':
                assert row['observed']==['decline'] and row['expected']==[]
                totals['decline_instead_of_silence']+=1
            else:
                expected = row['expected']
                if expected=='withhold purchase':
                    assert row['observed'] in ([],['decline'])
                else:
                    assert row['observed']==(['buy'] if expected=='order' else expected)
                totals['exact']+=1
            totals['order' if row['observed']==['buy'] else 'withhold']+=1
    return dict(files=files,totals=totals)


def collect(work, out):
    out.mkdir(exist_ok=True,parents=True)
    stage = work/'variants'
    source = work/'checkout'
    assert digest(FORK/'agent.py')==digest(FORK/'dist/agent.py')==REPAIR
    assert digest(FORK/'candidates/v8-recovery/agent.py')==RECOVERY
    assert digest(source/'agent.py')==digest(work/'rerun/agent.py')==PIN
    assert digest(work/'final/agent.py')==digest(stage/'integrated/agent.py')
    assert (source/'agent.py').stat().st_size==899700
    report = dict(sha256=PIN,selection='hold',cost_usd=0,stages={})

    def save(name, value):
        (out/name).write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')

    for name in ['N','N2','A','B1','B2','AB','evidence','schedule','integrated','reviewed','validated','checkout']:
        base = (stage if name in ('A','B1','B2','AB','evidence','schedule','integrated') else work)/name
        h = digest(base/'agent.py')
        gate = base/'gate'
        data = read(gate/'gate.json')
        assert data['ok'] and data['artifact_sha256']==h and data['compared']>=390
        assert data['artifact_bytes']==(base/'agent.py').stat().st_size < 900000
        assert all((gate/n).read_text().strip().endswith('PASS') for n in ('inheritance.txt','extras.txt'))
        assert 'added or changed but never reached: 0 []' in (gate/'source.txt').read_text()
        item = report['stages'][name] = dict(sha256=h,bytes=data['artifact_bytes'],compared=data['compared'])
        if name in ('N','N2'):
            assert regression(base,'replay')==dict(read(PARENT/'replay.json'),sha256=h)
            assert all(regression(base,'suite')['checks'].values())
            assert read(base/'archived.json')==dict(read(PARENT/'archived.json'),candidate_sha256=h)
            item.update(ordinary_parity=True,archived_parity=True)
        if name=='integrated':
            base = work/'final'
        for test in ('terminal/terminal','joint_tests','limit_tests','price_tests','historical','evidence_tests'):
            path = base/(test+'.json')
            if not path.is_file() or name in ('N','N2'):
                continue
            value=read(path)
            assert value['sha256']==h
            if test=='evidence_tests':
                failures=[dict(group=t['group'],case=t['case'],errors=t['errors']) for t in value['tests'] if t['errors']]
                item[test]=dict(total=len(value['tests']),failures=failures)
            else:
                assert not value.get('failed') and all(t['passed'] for t in value.get('rows',[]))
                item[test]='pass'
    assert not report['stages']['checkout']['evidence_tests']['failures']
    controls=read(source/'full/controls.json')
    assert controls['passed'] and controls['sha256']==PIN
    assert controls['checks']['legacy_losses']==['refusal-0-05-2','refusal-0-05-10']
    report['independent']=public(source)
    ordinary_data=regression(source,'replay')
    total=summary(list(ordinary_data['totals'].values()))
    assert total['total']==634 and total['retained']==441 and not total['unscored'] and not total['lost']
    report.update(ordinary=total,review=ordinary(ordinary_data))
    save('replay.json',ordinary_data)
    suite=regression(source,'suite')
    report['suite_review']=[k for k,v in suite['checks'].items() if not v]
    assert report['suite_review']==['b_fixtures_check.out']
    save('suite.json',suite)
    trace=Path((source/'trace.log').read_text().splitlines()[-1].split(' ')[0])
    assert read(trace)['sha256']==PIN
    shutil.copyfile(trace,out/'trace.json')
    record = read(source/'records.json')
    assert record['sha256']==PIN
    report['v9']=compare(read(work/'N2/records.json'),record)
    archive=read(source/'archived.json')
    assert archive['candidate_sha256']==PIN and not archive['errors']
    report['archive']={k:g['candidate'] for k,g in archive['summary'].items()}
    assert report['archive']['CE']['correct']==40 and report['archive']['KL']['correct']==11
    audit=read(source/'audit.json')
    assert audit['proposal']==PIN and not audit['release_eligible']
    report['d20']={k:v['preflight_parity'] for k,v in audit['groups'].items()}
    assert all(not x.get('disagree') for x in report['d20'].values())
    interfaces = read(HERE/'interfaces/interfaces.json')
    assert interfaces['engine_sha256']==dict(v8_repair=REPAIR,v8_recovery=RECOVERY,v9_final=V9,v10_final=PIN)
    report['d43']={arm:v['versions']['v10_final']['total_per_version'] for arm,v in interfaces['arms'].items()}
    for k in ('gate.json','extras.txt','source.txt','team.json','inheritance.txt'):
        shutil.copyfile(source/'gate'/k,out/k)
    for k in ('controls.json','price_tests.json','historical.json'):
        shutil.copyfile(source/'full'/k,out/k)
    for k in ('limit_tests.json','joint_tests.json','evidence_tests.json','archived.json','audit.json','terminal/terminal.json'):
        shutil.copyfile(source/k,out/Path(k).name)
    shutil.copyfile(work/'rerun/build.txt',out/'build.txt')
    report['programs']={str(p.relative_to(HERE)):digest(p) for p in sorted(HERE.rglob('*.py'))}
    save('summary.json',report)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    collect(Path(sys.argv[1]),Path(sys.argv[2]))
