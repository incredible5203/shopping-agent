"""Locate the first changed decision on public controls and verify the aggregate comparisons."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
BUILD=HERE.parent/'v10-build'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def load(path,pin):
    assert digest(path)==pin
    spec=importlib.util.spec_from_file_location('mock_'+pin[:8],path)
    engine=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    return engine


def check_reports(work):
    base=read(BUILD/'interfaces/interfaces.json')
    stages=read(HERE/'interfaces/interfaces.json')
    split=read(HERE/'interfaces/prefixes.json')
    pins=split['engine_sha256']
    recorded={k:h for k,size,h in (line.split() for line in (BUILD/'out/build.txt').read_text().splitlines())}
    for key,label in dict(v9='v9',A='terminal',limits='limits',receipt='receipt',AB='consent',checkout='currency').items():
        assert pins[key]==recorded[label]
    for key in set(pins).intersection(stages['engine_sha256']):
        assert pins[key]==stages['engine_sha256'][key]
    assert split['stage_report_sha256']==digest(HERE/'interfaces/interfaces.json')
    assert split['build_log_sha256']==digest(BUILD/'out/build.txt')
    for report in [stages,split]:
        assert report['baseline_report_sha256']==digest(BUILD/'interfaces/interfaces.json')
        assert report['controls_reproduced'] and report['worlds_per_arm']==720 and report['pairs_per_arm']==360
        for arm,data in report['arms'].items():
            assert data['adapter_sha256']==base['arms'][arm]['adapter_sha256']
            for version,prior in [('v9','v9_final'),('checkout','v10_final')]:
                expected=base['arms'][arm]['versions'][prior]['total_per_version']
                assert all(expected[k]==v for k,v in data['versions'][version].items())
            for key,edge in data['comparisons'].items():
                assert sum(edge['transitions'].values())==edge['verdict_changes']
                for measure,change in edge['paired_counts'].items():
                    left,right=key.split('_to_')
                    assert change['retained']+change['lost']==data['versions'][left][measure]
                    assert change['retained']+change['gained']==data['versions'][right][measure]
    for name in ('limits','receipt'):
        gate=work/name/'gate'
        result=read(gate/'gate.json')
        assert result['ok'] and result['artifact_sha256']==pins[name] and result['compared']>=390
        assert all((gate/f).read_text().strip().endswith('PASS') for f in ('inheritance.txt','extras.txt'))
        assert 'added or changed but never reached: 0 []' in (gate/'source.txt').read_text()
    return split


def main(work,dest):
    report=check_reports(work)
    lab=runpy.run_path(str(HERE/'amount/probe.py'))
    paths={k:work/k/'agent.py' for k in ('limits','receipt')}
    paths.update({k:work.parent/'f3v10/variants'/k/'agent.py' for k in ('A','AB')})
    engines={k:load(v, report['engine_sha256'][k]) for k,v in paths.items()}
    names=['v9','A','limits','receipt','AB','checkout']
    counts={n:Counter() for n in names}
    trials=[]
    for group,contract in read(HERE/'amount/evidence.json')['groups'].items():
        for key,row in contract['trials'].items():
            cap,mode,kind,route=key.split('/')
            amounts={'v9':row['v9'],'checkout':row['v10']}
            budget=float(cap) if '.' in cap else int(cap)
            for k,engine in engines.items():
                amounts[k]=lab['trial'](engine,contract['contract'],contract['raw_response'],budget,
                                        contract['budget_unit'],mode,kind=='view',route)
            for name in names:
                counts[name][row['expected']+' -> '+amounts[name]['result']]+=1
            cases={n:amounts[n]['result'] for n in names}
            edges=[p+' -> '+q for p,q in zip(names,names[1:]) if cases[p]!=cases[q]]
            trials.append(dict(group=group,route=key,expected=row['expected'],actual=cases,
                               changes=edges,receipt_returns=amounts['receipt']['read_bill_returns']))
    changed=Counter(x for t in trials for x in t['changes'])
    data=dict(summary=counts,changed=changed,tests=trials,inputs=dict(
        lab=digest(HERE/'amount/probe.py'),lab_outputs=digest(HERE/'amount/evidence.json'),
        report=digest(HERE/'interfaces/prefixes.json'),engines=report['engine_sha256']))
    with dest.open('x') as out:
        json.dump(data,out,indent=2)
        out.write('\n')
    print(changed,counts['receipt'])


if __name__=='__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    main(Path(sys.argv[1]), Path(sys.argv[2]))
