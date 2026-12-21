"""Check the two additional private aliases via a shared fully expanded source."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J.parent/'v89-plan/record-list-Codex.py'))
A=runpy.run_path(str(J.parent/'v90-plan/change-alias-Codex.py'))
def check(q):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    out={}
    for arm in ('slim','sender91'):
        code=T['build'](arm)
        full=T['D']['restore'](code)
        one=R['patch'](full)
        assert T['expand'](one)==full and T['compact'](one)==code
        if arm=='slim':assert one==T['base']
        script=T['meta'](one)
        proof=A['proof'](full)
        assert proof['after']==T['meta'](code)['sha256']and proof['code']['unchanged_nonmodule']>=2123
        assert script['bytes']-len(code.encode())==307
        out[arm]=dict(one_alias=script,expanded_proof=proof)
        print(arm,script,proof['code']['unchanged_nonmodule'],flush=True)
    file=q/'types-Codex.json'
    if q==J:assert json.loads(file.read_bytes())==json.loads(json.dumps(out))
    else:file.write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':check(Path(sys.argv[1]).resolve())
