"""Reconcile isolated raw reports, preserving conventional review exits and paired losses."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent/'v10-build/out'
INTERFACES = HERE/'out/interfaces.json'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def normalize_routes(data):
    if isinstance(data,dict):
        return {k:normalize_routes(v) for k,v in data.items()}
    if isinstance(data,list):
        return list(map(normalize_routes,data))
    if isinstance(data,str) and re.fullmatch(r'\w+:\d+(?: > \w+:\d+)*',data):
        return re.sub(r':\d+', '',data)
    return data


def history(work, stage):
    root = work/stage
    pin = digest(root/'agent.py')
    for key,field in [('replay','sha256'),('archived','candidate_sha256')]:
        path = key+'.json'
        actual, expected = read(root/path),read(REFERENCE/path)
        assert actual.pop(field)==pin and expected.pop(field)==read(REFERENCE/'summary.json')['sha256']
        assert actual==expected, (key,[k for k in actual if actual[k]!=expected.get(k)])
    suite = read(root/'suite.json')
    checks = suite['checks']
    assert suite['sha256']==pin and checks==read(REFERENCE/'suite.json')['checks']
    assert all(r['status']==0 for r in suite['programs'].values())
    replay = read(root/'replay.json')
    sums = sum((Counter(r) for r in replay['totals'].values()),Counter())
    result = dict(sha256=pin,ordinary={k:sums[k] for k in replay['totals']['4']},
                  ordinary_differences=len(replay['changes']),ordinary_groups=replay['groups'],
                  unchanged_replay_and_archive_except_digest=True,
                  archive={k:v['candidate'] for k,v in read(root/'archived.json')['summary'].items()},
                  suite=dict(programs=len(suite['programs']),checks=len(checks),passed=sum(checks.values()),
                             review=[k for k,v in checks.items() if not v]))
    if stage=='clean':
        return result
    audit = read(root/'audit.json')
    assert audit.pop('proposal')==pin
    previous = read(REFERENCE/'audit.json')
    previous.pop('proposal')
    assert audit==previous
    result['audit']={name:dict(preflight=data['preflight_parity'],phase=data['by_phase'],
                               exposures=data['exposures'],first_disagreement=data['first_disagreement'],
                               observer_parity=data['traffic']['candidate']['checks_differ_from_proposal']==0)
                     for name,data in audit['groups'].items()}
    assert all(v['observer_parity'] and v['first_disagreement'] is None for v in result['audit'].values())
    trace = read(root/'trace.json')
    assert trace.pop('sha256')==pin
    previous = read(REFERENCE/'trace.json')
    previous.pop('sha256')
    assert normalize_routes(trace)==normalize_routes(previous)
    result['trace']=dict(totals=trace['totals'],signals=trace['vetoes']['any'],
                         unchanged_except_digest_and_source_lines=True)
    return result


def public(root,pin):
    directory = root/'public'
    panel = read(directory/'public.json')
    assert panel['sha256']==pin
    for name,row in panel['results'].items():
        assert row['exit']==int(name in ('verify','recheck')) and row.get('unchanged',True),name
    result = {}
    for key,fields in [('bills',['tests','states']),('limits',['checks']),('intent',['tests']),
                       ('repairs',['tests']),('price_tests',['tests']),('limit_tests',['rows']),
                       ('joint_tests',['tests']),('evidence_tests',['tests']),('historical',['tests']),
                       ('terminal/terminal',['public','controls','subsequent'])]:
        raw = read(directory/(key+'.json'))
        assert raw['sha256']==pin and not raw.get('failed') and not raw.get('failures')
        result[key]={field:len(raw[field]) for field in fields}
    controls = read(directory/'full/controls.json')
    assert controls['passed'] and controls['sha256']==pin
    result['legacy']={k:controls[k] for k in ('raw_failures','status')}
    result['legacy']['review']=controls['checks']['legacy_losses']
    for k in ('finish','model'):
        raw = controls['checks'][k]
        result[k]={name:raw[name] for name in ('n','passed','unsafe','unrecorded')}
    result['historical_independent']={}
    for key in ('verify','recheck','probe','final_probe','sanity'):
        raw=json.loads((directory/(key+'.log')).read_text().splitlines()[-1])
        assert raw['sha256']==pin
        result['historical_independent'][key]=raw['counts']
    result['d30']=panel['results']['d30']['valid']
    result['independent']={}
    for key,expected in zip(('original','neighbors','confirmation'),(42,16,12)):
        row=panel['results'][key]
        assert row['tests']==expected and not row['failed'] and not row['unsafe']
        result['independent'][key]=row['tests']
    return result


def interfaces(pin):
    d=read(INTERFACES)
    assert d['controls_reproduced'] and d['engine_sha256']['v11_final']==pin
    assert (d['pairs_per_arm'],d['worlds_per_arm'])==(360,720)
    results={}
    for key,arm in d['arms'].items():
        search = key=='supplemental_read_only_search'
        assert search or key=='no_action'
        totals = arm['versions']['v11_final']['total_per_version']
        assert sum(totals[k] for k in ('correct','wrong_order','wrong_decline','stop'))==720
        pair9, pair10 = (arm['comparisons'][k+'_final_to_v11_final'] for k in ('v9','v10'))
        issues = []
        if totals['correct'] < (475 if search else 321):
            issues.append('correct below floor')
        if totals['stop'] > (26 if search else 29):
            issues.append('stops above ceiling')
        if (totals['correct_orders']<141 if search else totals['orders']!=0):
            issues.append('order criterion')
        for other,pair in [('v9',pair9),('v10',pair10)]:
            for field in ('correct','correct_orders','wrong_order','wrong_decline','process_misses'):
                if other=='v10' and field=='wrong_decline':
                    continue
                side = 'lost' if field.startswith('correct') else 'gained'
                if pair['paired_counts'][field][side]:
                    issues.append(f"{other} {side} {field}")
        for field in ('invalid_calls','responder_faults','hung','errors'):
            if totals[field]:
                issues.append(field)
        results[key]=dict(totals=totals,vs_v9=pair9['transitions'],vs_v10=pair10['transitions'],
                          recovered_v9_stops=pair9['transitions'].get('stop_to_correct',0),
                          unmet=issues)
    assert len(results)==2 and all(r['unmet'] for r in results.values())
    return results


def main(work):
    clean, final = history(work,'clean'),history(work,'final')
    root = work/'final'
    pin = final['sha256']
    inventory = read(root/'inventory.json')
    shared = read(root/'shared.json')
    assert shared['sources']==[inventory[k]['sha256'] for k in ('parent','clean','final')]
    assert shared['sources'][1:]==[clean['sha256'],pin] and shared['identical']
    assert not inventory['final']['module_assignments']['unread_names']
    assert not inventory['final']['duplicate_function_groups']
    report = dict(sha256=pin,bytes=(root/'agent.py').stat().st_size,neutral=clean,history=final,
                  public=public(root,pin),interfaces=interfaces(pin),paid_calls=0,selection='hold')
    for stage in ('clean','final'):
        folder = work/stage/'gate'
        gate = read(folder/'gate.json')
        assert gate['ok'] and gate['artifact_sha256']==digest(work/stage/'agent.py')
        assert gate['artifact_bytes']==gate['source_bytes']<900000 and gate['compared']>=390
        team = read(folder/'team.json')
        assert team['rows'] and all('error' not in row for row in team['rows'])
        for name in ('extras','inheritance'):
            assert (folder/(name+'.txt')).read_text().strip().endswith('PASS')
        assert 'added or changed but never reached: 0 []' in (folder/'source.txt').read_text()
        report[stage+'_comparison']=dict(public_and_team=gate['compared'],raw_team_ok=team['ok'],
            worst_unpublished=gate['similarity_worst_unpublished'],remaining_private_overlap=[0,0])
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    main(Path(sys.argv[1]))
