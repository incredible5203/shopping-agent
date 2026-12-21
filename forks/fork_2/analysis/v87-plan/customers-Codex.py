"""Recount prior v86 buyer contracts and a new independent set on disposable sources."""
from pathlib import Path
from hashlib import sha256
from multiprocessing import get_context
from itertools import product
from tempfile import TemporaryDirectory
import sys,runpy,json,lzma
J=Path(__file__).parent
P=Path('forks/fork_2/analysis/v86-plan')
T=runpy.run_path(str(J/'arrival-trial-Codex.py'))
A=runpy.run_path(str(P/'arrival-Codex.py'))
H=runpy.run_path(str(P/'arrival-histories-Codex.py'))
W=A['W']
PIN='2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65'
def run(task):
    return A['run_arm'](task)
def evaluate(root,specs,name,variants):
    rows={}
    scores={}
    with TemporaryDirectory(dir=root)as tmp:
        jobs=[]
        for arm,src in variants.items():
            f=Path(tmp)/(arm+'.py')
            f.write_text(src)
            jobs.append((arm,f,specs))
        with get_context('fork').Pool(min(4,len(jobs)))as pool:
            rows.update(zip(variants,pool.map(run,jobs),strict=True))
    for arm,data in rows.items():
        stats=W['summarize'](data)
        stats.update(sha256=sha256(variants[arm].encode()).hexdigest(),size=len(variants[arm].encode()),
            changes=A['comparison'](rows['base'],data,specs),correct_orders=sum(r['end']=='buy' and not r['errors'] for r in data.values()))
        scores[arm]=stats
        print(name,arm,stats['passed'],stats['correct_orders'],stats['errors'],{k:v['count']for k,v in stats['changes'].items()},flush=True)
    records=lzma.compress(json.dumps(dict(specs=specs,rows=rows),sort_keys=True,separators=(',',':')).encode(),preset=5)
    (root/(name+'-Codex.json.xz')).write_bytes(records)
    (root/(name+'-Codex.json')).write_text(json.dumps(dict(contracts=len(specs),repeats=len(list(specs)[::-19]),archive=sha256(records).hexdigest(),arms=scores),sort_keys=True,indent=1)+'\n')
def main(root,source,groups,picks):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sha256(source.read_bytes()).hexdigest()==PIN
    root.mkdir(exist_ok=True,parents=True)
    names=picks.split(',')
    variants={arm:T['variant'](source.read_text(),arm)for arm in names}
    assert names[0]=='base'
    for k in groups.split(','):
        if k=='weaving':specs=A['make_specs']()
        elif k=='dialogue':specs=H['fixture']()
        else:
            assert k=='fresh'
            specs=runpy.run_path(str(J/'delivery-shop-Codex.py'))['make'](A)
        evaluate(root,specs,k,variants)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
