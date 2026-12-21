"""Reopen the 196 negative and positive inscription cases on the proposed program."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
V=runpy.run_path(str(A/'v99-build/caption-Codex.py'))
T,H,sha,pack,decode=[V[k]for k in ('T','H','sha','pack','decode')]
def run(q):
    path=q/'arms/reply.py'
    meta=json.loads((q/'meta.json').read_bytes())['reply']
    assert sha(path.read_bytes())==meta['sha256']
    cases=decode(A/'v90-plan/caption-stress-Codex.json.xz')['cases']
    raw=decode(A/'v99-build/stress-Codex.json.xz')
    # Rebuild the cases in their original key order, including multi-line cart writes.
    generated=runpy.run_path(str(A/'v90-plan/caption-stress-Codex.py'))['cases']()
    assert json.loads(pack(generated))==cases
    pair=H['FIX']['load'](str(path))
    observed=json.loads(pack({k:H['visit'](pair,c)for k,c in generated.items()}))
    assert observed==raw['aligned']and len(observed)==196
    result=dict(program=meta,inputs=sha(pack(cases)),observed=sha(pack(observed)),
                stats=T['assess'](cases,raw['aligned'],observed)['total'])
    (J/'wording-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(result['stats'])
if __name__=='__main__':run(Path(sys.argv[1]))
