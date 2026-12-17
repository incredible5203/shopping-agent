"""Build only disposable modules. Hold a changed control for inspection, even if its score increases."""
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from hashlib import sha256
from pathlib import Path
import argparse
import json
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import room
import views

FORK=room.FORK
ROOT=FORK.parents[1]
SNAPSHOT='cc4a3ee954905811e87d14404420f0d7c6b6f53d'
FREEZE='fc36a24b24f9cbe93813d190122f36a9a3e80284'
V0='050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f'
TMP=Path('/tmp/oro-f4-v1/v3-research')


def check_pins(*, live=False):
    assert __debug__
    for commit,name,pin in [(SNAPSHOT,'agent.py',room.PIN),(SNAPSHOT,'dist/agent.py',room.PIN),
                            (FREEZE,'agent_v2.py',room.PIN),(FREEZE,'agent_v0.py',V0)]:
        path=FORK/name
        raw=subprocess.check_output(['git','show',commit+':'+str(path.relative_to(ROOT))],cwd=ROOT)
        assert sha256(raw).hexdigest()==pin
        if live or commit==FREEZE:
            assert raw==path.read_bytes()


@cache
def trial(arm, depth):
    if arm=='v2':
        return room.V2.read_text()
    assert set(arm)<=set('RVEPSTQABCD') and len(set(arm))==len(arm)
    if 'V' in arm:
        return views.factor(trial(arm.replace('V','') or 'v2',depth),depth)[0]
    if 'R' in arm:
        return room.factor(trial(arm.replace('R','') or 'v2',depth),depth)[0]
    source=room.V2.read_text()
    for symbol,file,fn in [('E','cart','transform'),('P','cart','protect_dedicated'),
                           ('S','stock','transform'),('T','stock','strict'),('Q','stock','scoped')]:
        if symbol in arm:
            source=runpy.run_path(str(HERE/file/'trial.py'))[fn](source)
    selection=''.join(c for c in arm if c in 'ABCD')
    if selection:
        source=runpy.run_path(str(HERE/'choice/trial.py'))['apply'](source,selection)
    return source


def fingerprint(obj):
    return sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def differences(base,test):
    diffs=[]
    for group,rows in base['panels'].items():
        for i,(before,after) in enumerate(zip(rows,test['panels'][group],strict=True),1):
            if before!=after:
                diffs.append(dict(panel=group,index=i,v2=before,trial=after))
    return diffs


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--depth',type=int,required=True)
    parser.add_argument('--arms',nargs='+',required=True)
    parser.add_argument('--guards',nargs='+',required=True)
    parser.add_argument('--cache',type=Path,help='Optional local cache for unchanged input and fixture bytes')
    args=parser.parse_args()
    check_pins()
    assert args.arms[0]=='v2' and 'v2' in args.guards and set(args.guards)<=set(args.arms)
    TMP.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(dir=TMP))
    sources={name:trial(name,args.depth) for name in args.arms}
    unshared_sources={name:trial(name.replace('R','').replace('V','') or 'v2',args.depth)
                      for name in args.arms if set('RV')&set(name)}
    fixture_files=[HERE/'panels.py',HERE.parent/'v0-audit/purchase/observed.jsonl',
                   HERE.parent/'v2-eval/offline/paired.jsonl']
    for sub in ('v0','v0-audit','v1-build','v2-plan','v2-build','v2-eval/offline'):
        fixture_files.extend(sorted((HERE.parent/sub).rglob('*.py')))
    salt=fingerprint([sys.version]+[sha256(p.read_bytes()).hexdigest() for p in fixture_files])
    paths={name:work/(name+'.py') for name in args.arms}
    for name,src in sources.items():
        paths[name].write_text(src)
    print(work,file=sys.stderr,flush=True)
    def run(name):
        cmd = [sys.executable,'-IB',str(HERE/'panels.py'),str(paths[name])]
        if name in args.guards:
            cmd+=['--guards']
        if args.cache:
            args.cache.mkdir(parents=True,exist_ok=True)
            hit=args.cache/(fingerprint([salt,sources[name],name in args.guards])+'.json')
        if args.cache and hit.is_file():
            data=json.loads(hit.read_bytes())
        else:
            data=json.loads(subprocess.check_output(cmd))
            if args.cache:
                hit.write_text(json.dumps(data,sort_keys=True))
        assert data['sha256']==sha256(paths[name].read_bytes()).hexdigest()
        return data
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=dict(zip(args.arms,pool.map(run,args.arms)))
    baseline=result['v2']
    summary=dict(snapshot=SNAPSHOT,freeze=FREEZE,control=room.PIN,v0=V0,depth=args.depth,fixture_hash=salt,
                 scope='Offline only. Overlapping development tests. Exact hashes cover all returned fields including action names, requests, checks and wording where recorded.',
                 reference_panels={k:dict(rows=len(v),passed=sum(x['ok'] is True for x in v),ungraded=sum(x['ok'] is None for x in v),
                                          requests=sum(x['requests'] for x in v),digest=fingerprint(v))
                                   for k,v in baseline['panels'].items()},
                 reference_extras=baseline['extra'],reference_suites=baseline['self_check'],arms={})
    for name,row in result.items():
        data=paths[name].read_bytes()
        neutral={}
        if name in unshared_sources:
            unshared=unshared_sources[name]
            method,levels=(views,views.VIEWS) if 'V' in name else (room,room.SPECS)
            shared,counts=method.factor(unshared,args.depth)
            assert shared==data.decode() and method.prove(unshared,shared,counts),name
            neutral=dict(expanded_equal=True,through=levels[args.depth-1][0],counts=counts,unshared_bytes=len(unshared.encode()))
        changes=differences(baseline,row)
        extra=[k for k in baseline['extra'] if baseline['extra'][k]!=row['extra'][k]]
        suites=None
        if 'suites' in row:
            suites={k: fingerprint(s) for k,s in row['suites'].items()}
        changed=[k for k,v in row.get('suites',{}).items() if baseline['suites'][k]!=v]
        summary['arms'][name]=dict(sha256=row['sha256'],bytes=len(data),size_ok=len(data)<900000,neutral=neutral,
                                    panels=fingerprint(row['panels']),changed_rows=changes,extra_changed=extra,
                                    suite_hashes=suites,changed_suites=changed)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
