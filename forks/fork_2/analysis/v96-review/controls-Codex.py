"""Re-run the selected and extended receipt controls under the original experimental protocol."""
from pathlib import Path
from multiprocessing import get_context
import runpy, sys, json, subprocess

A = Path(__file__).resolve().parent
G = runpy.run_path(str(A/'combined-Codex.py'))
J, H, D, sha, pack, read = [G[k] for k in ('J','H','D','sha','pack','read')]

def execute(name):
    pair = H['load'](str(q/'arms/pair.py'))
    control = G['control'](name)
    rows = {k:H['visit'](m,pair,c) for k,(m,c) in groups[name].items()}
    assert rows == control['base96'] | control['window']
    return name,dict(count=len(rows),digest=sha(pack(rows)))

def check(q):
    global groups
    results = {}
    groups = G['decks']()
    with get_context('fork').Pool(3) as pool:
        results['histories'] = dict(pool.map(execute,['follow','language','cross','recovery']))
    results['probes'] = {}
    for trial in ('pair','combined'):
        work = q/(trial+'-probes')
        (work/'arms').mkdir(exist_ok=True,parents=True)
        for arm,key in [('base96','base96'),('window',trial)]:
            data = (q/'arms'/(key+'.py')).read_bytes()
            (work/'arms'/(arm+'.py')).write_bytes(data)
        subprocess.run([sys.executable,'-IB',str(J/'challenge-Codex.py'),str(work),'--window'],check=True)
        assert (work/'challenge-joint.json.xz').read_bytes()==(J/'challenge-joint-Codex.json.xz').read_bytes()
        results['probes'][trial]=read(work/'challenge-joint.json')
    return results

if __name__ == '__main__':
    if len(sys.argv)>1:
        q = Path(sys.argv[1])
        results = check(q)
        (q/'controls.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
    else:
        results = read(A/'controls-Codex.json')
    for n,r in results['histories'].items():
        control = G['control'](n)
        assert r == dict(count=len(control['base96']),digest=sha(pack(control['base96']|control['window'])))
    assert results['probes']==dict.fromkeys(('pair','combined'),read(J/'challenge-joint-Codex.json'))
    print('Matched 3,408 seller histories and both 304-state probes.')
