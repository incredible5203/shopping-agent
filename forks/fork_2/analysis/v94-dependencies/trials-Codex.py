"""Reconstruct the original decision and its wait experiments under distinct names."""
from pathlib import Path
import ast,sys,json,runpy,subprocess
from functools import lru_cache
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v94-plan'
F=P.parent.parent
H=runpy.run_path(str(P/'continuity-Codex.py'))
T=H['M']['T']
base,pin,meta=T['base'],T['pin'],T['meta']
names=('base93','scope94','alias','same','wait','linked94','sticky')
@lru_cache(None)
def build(n):
    assert n in names
    return T['build'](n)if n in names[:2]else H['source'](dict(alias='shared',linked94='together').get(n,n))
def proof():
    ref='b11fe37fa7e74159400606ccfe81c1a2041cac92'
    for k in ('agent_v93.py','agent.py','dist/agent.py'):
        assert subprocess.check_output(['git','show',ref+':'+str(F/k)])==base.encode()
    files=subprocess.check_output(['git','ls-tree','-r',ref,'--',str(P)]).decode().splitlines()
    assert len(files)==84
    assert subprocess.check_output(['git','hash-object','--',*[r.split('\t')[1]for r in files]]).decode().splitlines()==[r.split()[2]for r in files]
    assert T['proof']()==json.loads((P/'sources-Codex.json').read_bytes())
    original=build('scope94')
    assert '_rxall'not in original and original.count('re.findall(')==62
    restored=build('alias').replace('from re import findall as _rxall\n','').replace('_rxall(','re.findall(')
    assert restored==original
    tree=ast.parse(build('alias'))
    decl,=[n for n in tree.body if isinstance(n,ast.ImportFrom)and n.names[0].asname=='_rxall']
    tree.body.remove(decl)
    calls=0
    for node in ast.walk(tree):
        if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='_rxall':
            node.func=ast.parse('re.findall',mode='eval').body
            calls+=1
        assert not(isinstance(node,ast.Attribute)and node.attr=='findall'and not isinstance(node.ctx,ast.Load))
    assert calls==62 and ast.dump(tree)==ast.dump(ast.parse(original))
    programs={}
    for n in names:
        s=build(n)
        compile(s,n,'exec')
        programs[n]=meta(s)
        assert programs[n]['room']>=0
    assert programs['linked94']==json.loads((P/'continuity-Codex.json').read_bytes())['programs']['together']
    return dict(control=ref,files=len(files),calls=calls,programs=programs)
if __name__=='__main__':
    data=proof()
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        src=json.loads((q/'sources.json').read_bytes())
        src['trials'].update(data['programs'])
        for n in names:(q/f'arms/{n}.py').write_text(build(n))
        (q/'sources.json').write_text(json.dumps(src,sort_keys=True))
    print(json.dumps(data,sort_keys=True,indent=1))
