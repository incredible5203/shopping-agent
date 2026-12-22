"""Run the unchanged historical scorers and compare the selected experiment with frozen v119."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=J.parent
E=T['E']
def main(q,out,mode):
    if mode=='prepare':
        meta=json.loads((q/'meta.json').read_text())
        data=(T['F']/'agent_v110.py').read_bytes()
        meta['base110']=json.loads((T['B']/'history-Codex.json').read_text())['programs']['base110']
        assert E['sha'](data)==meta['base110']['sha256']
        (q/'arms/base110.py').write_bytes(data)
        (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
    elif mode=='dialogue':
        T['adapt'](T['U']/'dialogue-Codex.py',[('v118-build','v119-build')])['main'](q,out)
    elif mode=='increases':
        (out/'sellers-Codex.json.xz').write_bytes((T['B']/'sellers-Codex.json.xz').read_bytes())
        runpy.run_path(str(T['U']/'increase-Codex.py'))['main'](q,out)
        assert E['raw'](out/'increase-Codex.json.xz')==E['raw'](T['B']/'increase-Codex.json.xz')
        (out/'sellers-Codex.json.xz').unlink()
    else:
        sys.argv=['replay',str(q),mode,'-','selected']
        runpy.run_path(str(A/'v112-plan/replay-Codex.py'),run_name='__main__')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
