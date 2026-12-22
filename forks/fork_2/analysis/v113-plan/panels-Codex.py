"""Repeat unchanged probes on the complete-price family and compare with frozen observations."""
from pathlib import Path
import runpy,sys,json,lzma,hashlib
K=Path(__file__).resolve().parent
def run(q,out):
    sys.argv=[sys.argv[0],str(q),str(out)]
    def invoke(file,edits):
        env=dict(__file__=str(file))
        body=file.read_text()
        for a,b in edits:
            assert body.count(a)==1,a
            body=body.replace(a,b)
        exec(compile(body,str(file),'exec'),env)
        env['main'](q,out)
    arms="('base','compact','bounded','loose','strict','mapped','selected')" if (q/'arms/mapped.py').exists() else "('base','compact','bounded','loose','strict','selected')"
    invoke(K/'partial-Codex.py',[
        ('meta=build(q)',"meta=json.loads((q/'meta.json').read_bytes())['strict']"),
        ("('base','bounded','selected','strict')",arms)])
    invoke(K/'boundary-Codex.py',[
        ("('base','compact','stop','pause','read','bounded','check','selected')",arms),
        ("rows['pause']","rows['bounded']"),("assert rows['selected']['proof']==rows['check']['proof']","assert rows['selected']['proof']['regular']['first_scope']")])
    invoke(K/'baskets-Codex.py',[
        ("('base','stop','pause','read','bounded','both','selected','check','compact')","('selected','compact','strict')")])
    file=K.parent/'v112-plan/entry-Codex.py'
    env=dict(__file__=str(file))
    exec(compile(file.read_text().split('allrows={}')[0],str(file),'exec'),env)
    expected=json.loads(lzma.open(file.with_suffix('.json.xz')).read())['rows']['selected']
    results={}
    for arm in ('compact','selected'):
        rows=env['run'](arm)
        assert json.loads(json.dumps(rows))==expected
        if arm=='selected':assert env['run'](arm,True)==rows
        results[arm]={g:len(v)for g,v in rows.items()}
    (out/'entry-Codex.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
    print(results,flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
