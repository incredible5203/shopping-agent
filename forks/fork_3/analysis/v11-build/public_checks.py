"""Run public mock-store checks on a single hash and retain every reader's disposition."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v10-build'


def run(path, dest, core, jobs):
    path = path.resolve()
    data = path.read_bytes()
    digest = sha256(data).hexdigest()
    assert len(data) < 900000
    dest.mkdir(parents=True, exist_ok=False)
    args = [path, digest]
    commands = {key: [OLD/(key+'.py'), *args, dest/(key+'.json')]
                for key in ('limit_tests','price_tests','joint_tests','evidence_tests')}
    commands['historical'] = [OLD/'evidence_tests.py',*args,dest/'historical.json','--historical']
    commands['terminal'] = [OLD/'terminal_tests.py', *args, dest/'terminal']
    commands['controls'] = [OLD/'controls.py', *args, dest/'full']
    commands['d30'] = [HERE/'d30.py',*args]
    for key in ('probe','verify','recheck','final_probe','sanity'):
        commands[key] = [OLD/'independent'/f'{key}.py', *args]
    if core:
        commands['bills'] = [HERE/'bill_checks.py',path,dest/'bills.json']
        for key in ('limits','intent'):
            commands[key] = [HERE/f'{key}_checks.py',*args,dest/f'{key}.json']
        commands['repairs'] = [HERE/'recovery_checks.py',*args,dest/'repairs.json']
        commands['original'] = [HERE/'independent/probe.py',path]
        commands['neighbors'] = [HERE/'independent/probe.py','--neighbors',path]
        commands['confirmation'] = [HERE/'independent/confirm.py',path]
    def check(key):
        script, *rest = commands[key]
        log = dest/(key+'.log')
        with log.open('x') as out:
            ret = subprocess.run([sys.executable,'-I','-B',str(script),*map(str,rest)],stdout=out,stderr=subprocess.STDOUT,timeout=900)
        summary = dict(exit=ret.returncode,reader=sha256(script.read_bytes()).hexdigest())
        if script.parent==HERE/'independent':
            if not ret.returncode:
                panel = json.loads(log.read_bytes())
                assert panel['sha256']==digest
                summary.update(panel)
                summary['unchanged'] = not (panel['failed'] or panel['unsafe'])
        elif script.parent.name=='independent':
            raw = (script.parent/f'checkout-{key}.jsonl').read_text().splitlines()
            now = log.read_text().splitlines()
            summary['unchanged'] = len(raw)==len(now) and now[:-1]==raw[:-1]
            summary['cases'] = len(now)-1
        elif key=='d30' and ret.returncode==0:
            rows = json.loads(log.read_bytes())
            assert rows['agent_sha256']==digest
            summary['valid'] = {section:sum(r['valid'] for r in rows[section].values()) for section in ('original_25','fresh','directed')}
            if core:
                assert summary['valid']==dict(original_25=25,fresh=4,directed=2)
        print(key,ret.returncode,summary.get('unchanged',''),flush=True)
        return key,summary
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        report = dict(pool.map(check,commands))
    assert data == path.read_bytes()
    (dest/'public.json').write_text(json.dumps(dict(sha256=digest,results=report),indent=2)+'\n')
    return int(any(v['exit']!=int(k in ('verify','recheck')) or not v.get('unchanged',True) for k,v in report.items()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--neutral',action='store_true')
    parser.add_argument('--jobs',type=int,default=3)
    a = parser.parse_args()
    if not __debug__:
        raise SystemExit('Assertions required')
    sys.exit(run(a.source,a.output,not a.neutral,a.jobs))
