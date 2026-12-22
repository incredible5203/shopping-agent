"""Re-run historical tests with the original fixtures and compare with the v107 trial archives."""
from pathlib import Path
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
P=J.parent/'v107-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def check(q,study):
    meta=read(q/'meta.json')[arm]
    assert sha((q/f'arms/{arm}.py').read_bytes())==meta['sha256']
    path=P/(study+'-Codex.py')
    body=path.read_text().split("if __name__=='__main__'")[0]
    body=body.replace("name='reply'","name='both'").replace('arms/chain.py','arms/both.py').replace("read(q/'meta.json')['chain']","read(q/'meta.json')['both']")
    body=body.replace("name='both'",f"name='{arm}'").replace('arms/both.py',f'arms/{arm}.py').replace("read(q/'meta.json')['both']",f"read(q/'meta.json')['{arm}']")
    from types import ModuleType
    module=ModuleType('v109_'+study)
    sys.modules[module.__name__]=module
    env=vars(module)
    env['__file__']=str(path)
    exec(compile(body,str(path),'exec'),env)
    if study=='legacy':
        data,raw=env['evaluate'](q,arm)
        old=read(P/'chain-products-Codex.json')
        assert data['panels']==old['panels'] and sha(raw)==old['archive']
    elif study=='sellers':
        data=env['run'](q)
        assert {k:v['n']for k,v in data['records'].items()}==dict(recheck=768,revised=240,snapshot=384)
    else:
        data=env['report'](env['collect'](q))
        assert data['results']==read(P/'retained-Codex.json')['results']
    assert data['program']==meta
    return data
if __name__=='__main__':
    arm='scale' if '--scale'in sys.argv else 'complete' if '--complete'in sys.argv else 'suite' if '--suite'in sys.argv else 'ready'
    dest=J/(sys.argv[2]+f'-{arm}-Codex.json')
    result=check(Path(sys.argv[1]),sys.argv[2])
    if '--capture'in sys.argv:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==read(dest)
