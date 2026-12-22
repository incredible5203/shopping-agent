"""Resolve the two direct v24 private serializer lookups for the pinned trial only."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import sys,runpy,json,inspect
J=Path(__file__).resolve().parent
A=J.parent
arm='scale'if '--scale'in sys.argv else 'complete'if '--complete'in sys.argv else 'ready'
pin=runpy.run_path(str(J/'trials-Codex.py'))['variants']((A.parent/'agent_v108.py').read_bytes())[arm]
pin=sha256(pin.encode()).hexdigest()
def main(q):
    source=(q/f'arms/{arm}.py').resolve()
    assert sha256(source.read_bytes()).hexdigest()==pin
    code=(A/'v25-build/independent.py').read_text()
    anchor='    original = (K / title).read_text()'
    assert code.count(anchor)==1
    code=code.replace(anchor,anchor+'''
    if test=='pages':
        probe="    m, _ = lib['load'](str(source.resolve()))"
        assert original.count(probe)==1 and original.count('m._dump(')==2
        original=original.replace('m._dump(', 'serializer(')
        original=original.replace(probe,probe+"\\n    serializer=m._d if sha256(source.read_bytes()).hexdigest()=='%s'else m._dump")
'''%pin)
    g=runpy.run_path(str(A/'v54-plan/gates-Codex.py'))
    with TemporaryDirectory()as d:
        path=Path(d)/'independent.py'
        path.write_text(code)
        check=inspect.getsource(g['gates'])
        key='G/"independent.py"'
        assert check.count(key)==1
        g.update(adapter=path)
        exec(compile(check.replace(key,'adapter'),'v24-interface','exec'),g)
        r=g['gates'](source,Path(d)/'checked',Path(sys.argv[2]).resolve())
    assert r['sha256']==pin and r['pages']==21 and r['resource_scenarios']==9
    (q/'gates.json').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    print('All page comparisons and independent checks completed')
if __name__=='__main__':main(Path(sys.argv[1]))
