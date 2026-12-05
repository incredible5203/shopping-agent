"""Read-only miner assessment of Wesley's published R14 SINGLE probes.

Only new records beneath this script's directory are created. Current source,
current artifact and exact Git v9 sources use the original entrypoint/harness.
The original probe files are run unchanged and never used as output paths.
"""
from pathlib import Path
import argparse, contextlib, datetime, hashlib, importlib.util, io, json, os, runpy, subprocess, sys, time
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round14-0e4b26d/single'

def sha(path):
    data = path.read_bytes()
    return {'path': str(path.relative_to(ROOT)), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def new(path, data):
    with path.open('x') as stream:
        stream.write(data)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode', choices=['source', 'artifact', 'v9'], required=True)
    p.add_argument('--probe', required=True)
    p.add_argument('--local', action='store_true')
    args = p.parse_args()
    script = (OUT if args.local else PROBES) / (args.probe + '.py')
    assert script.parent == (OUT if args.local else PROBES) and script.is_file()
    if args.mode == 'artifact':
        targets = {s: ROOT / 'miners/01_single_precision' / n for s,n in [('S0','agent.py'),('S1','agent_v1.py')]}
    elif args.mode == 'source':
        targets = {s: ROOT / 'implementations/single_precision' / n for s,n in [('S0','agent.py'),('S1','alternate.py')]}
    else:
        targets = {s: OUT / 'v9' / n for s,n in [('S0','agent.py'),('S1','alternate.py')]}
    prefix = OUT / (args.mode+'-'+args.probe)
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    paths = [ROOT / x for x in tracked if x and (ROOT/x).is_file()]
    before = {str(x.relative_to(ROOT)): sha(x) for x in paths}
    invocation = {'command': sys.argv, 'cwd': str(ROOT), 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'mode': args.mode, 'pythonpath': os.environ.get('PYTHONPATH'), 'probe': sha(script), 'targets': {k:sha(v) for k,v in targets.items()},
                  'entrypoint': 'run_episode(environment, telemetry=events)', 'network': False,
                  'adapter': 'Original base7/harness; target module paths and per-episode recording only.'}
    new(prefix.with_suffix('.invocation.json'), json.dumps(invocation, indent=2)+'\n')
    sys.path.insert(0,str(PROBES))
    os.environ['ORO_PRIVATE_ROOT'] = str(ROOT)
    import base7
    for k,path in targets.items():
        spec = importlib.util.spec_from_file_location('r8_'+args.mode+'_'+k, path)
        mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod)
        base7.AGENTS[k] = mod
    original = base7.run
    count = 0
    start = time.monotonic()
    with prefix.with_suffix('.jsonl').open('x') as trace, prefix.with_suffix('.out').open('x') as stdout, prefix.with_suffix('.err').open('x') as stderr:
        def record(agent, world, contract, **hooks):
            nonlocal count
            result = original(agent,world,contract,**hooks)
            row = {k:v for k,v in result.items() if not k.startswith('_')}
            row.update(agent=(str(Path(agent.__file__).relative_to(ROOT)) if Path(agent.__file__).is_relative_to(ROOT) else str(Path(agent.__file__))), query=world.query, tool_calls=world.calls,
                       entrypoint='run_episode', events=result.get('_events',[]), model_tasks=[{'system':r['messages'][0]['content'].split('\n')[0], 'context':r['messages'][-1]['content']} for r in result['_model'].requests])
            trace.write(json.dumps(row,default=str)+'\n'); trace.flush(); count += 1
            return result
        base7.run = record
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            runpy.run_path(str(script), run_name='__main__')
    after = {str(x.relative_to(ROOT)): sha(x) for x in paths}
    changed = [k for k in before if before[k] != after[k]]
    result = {'mode':args.mode,'probe':args.probe,'episodes':count,'seconds':round(time.monotonic()-start,3),
              'tracked_files_checked':len(paths),'changed_originals':changed,
              'outputs': [sha(prefix.with_suffix(ext)) for ext in ('.out','.err','.jsonl')]}
    new(prefix.with_suffix('.result.json'),json.dumps(result,indent=2)+'\n')
    assert not changed, changed
    print(json.dumps(result))
if __name__ == '__main__':
    main()
