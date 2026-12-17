"""Repeat the full open matrix on the duty ablations and their byte-saving changes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial as fix

e = fix.e


def check(name, folder):
    src = fix.variant(name)
    raw = src.encode()
    path = Path(folder)/(name+'.py')
    path.write_bytes(raw)
    expected = json.loads((e.HERE/'paired.json').read_bytes())
    # All prior controls with a changed outcome concern the same three simple approvals.
    def run(script,*args):
        return json.loads(subprocess.check_output([sys.executable,'-IB',str(script),*map(str,args)]))
    rows = run(e.PREV/'panels.py',path,'--guards')
    assert rows['sha256']==sha256(raw).hexdigest()
    reference = 'v3' if name in ('v3','D','neutral','broad_neutral') else 'DJ'
    oracle = expected['arms'][reference]
    assert rows['extra']==expected['reference_extras']
    assert rows['self_check']==expected['reference_suites']
    assert {k:e.digest(v) for k,v in rows['panels'].items()}=={k:v['digest'] for k,v in oracle['panels'].items()}
    assert {k:e.digest(v) for k,v in rows['suites'].items()}==oracle['suite_hashes']
    approval = run(e.HERE/'approval/probe.py',path)
    ref = json.loads((e.HERE/'integrated.json').read_bytes())['comparison'][reference]['approval']
    assert approval.pop('sha256')==rows['sha256']
    ref.pop('sha256')
    assert approval==ref
    return dict(sha256=rows['sha256'],bytes=len(raw),fits=len(raw)<900000,matched=reference,
                panels=e.digest(rows['panels']),administrative=e.digest(rows['extra']),
                suites=e.digest(rows['suites']),approval=e.digest(approval))


def main():
    e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=e.TMP) as folder:
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows = dict(zip(fix.ARMS,pool.map(lambda name: check(name,folder),fix.ARMS),strict=True))
    for name,base,depth in [('neutral','v3',4),('combined','limited',4),
                            ('broad_neutral','v3',6),('purchase','unshared',6)]:
        src=fix.variant(base)
        shared,counts=e.space.factor(src,depth)
        assert shared==fix.variant(name) and e.space.prove(src,shared,counts)
        assert all(rows[name][k]==rows[base][k] for k in ('matched','panels','administrative','suites','approval'))
        rows[name].update(expanded_equal=True,counts=counts)
    return rows


if __name__=='__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
