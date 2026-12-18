"""Run retained open fixtures on disposable bytes. Compare real rows before compacting."""
from pathlib import Path
import importlib
import json
import re
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy18 import ARM, PIN, v


def physical(name):
    old=v.HERE.parent/'v17-build'
    sys.path.insert(0,str(old))
    h=importlib.import_module(name)
    prior=v.c.read(old/'out'/(name+'.json'))
    files={code:v.write(code) for code in (['R','F','T','RF','RT','FT','RFT','H','E','RFTE','RFSTU','Z',ARM] if name=='dialogue' else [ARM])}
    def disposable(path):
        assert path in files.values() and path.read_text()==v.variant(path.stem)
    body=h.run.__code__
    assert body.co_filename==str(old/(name+'.py'))
    source=(old/(name+'.py')).read_text().split('def run():',1)[1].split("if __name__==",1)[0]
    # The original equality check expects two files. This is a set of distinct ablations.
    source=v.swap(source,"    assert report['source']==report['distribution']","    assert report")
    env=dict(vars(h),CONTROL=v.write('base'),FILES=files,actual=disposable)
    exec(compile('def run():'+source,str(old/(name+'.py')),'exec'),env)
    result=env['run']()
    assert result.get('inputs')==prior.get('inputs')
    arms=result['arms']
    assert arms['base']['rows']==prior['arms']['source']['rows']
    assert arms['base']['sha256']==v.PIN and arms[ARM]['sha256']==PIN
    from hashlib import sha256
    for code,entry in arms.items():
        rows=entry['rows']
        if name!='dialogue':
            assert rows==prior['arms']['source']['rows']
        entry['digest']=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
        if code not in ('base','H',ARM) or name!='dialogue':
            del entry['rows']
    return result


def repeat(name):
    old=v.HERE.parent/'v17-plan'
    sys.path.insert(0,str(old))
    source=(old/(name+'.py')).read_text()
    source=v.swap(source,'from anatomy17 import v,ARM','from anatomy18 import v,ARM')
    arms="('base','RFSTU','Z',ARM)"
    if name in ('customer17','sequence17','follow17'):
        arms="('base','R','F','T','RF','RFSTU','Z',ARM)"
    source,n=re.subn(r"    for (arm|code) in [(\[]'base'.*?ARM[)\]]:",r"    for \1 in "+arms+":",source)
    assert n==1
    if name=='shop17':
        source=v.swap(source,"            assert rows==old['arms']['source']['rows']",
                      "            assert f.digest(rows)==v.c.read(v.HERE.parent/'v17-plan/out/shop17.json')['arms']['BDNQU']['digest']")
    env=dict(__file__=str(old/(name+'.py')),__name__='v18_repeat')
    exec(compile(source,env['__file__'],'exec'),env)
    data=env['run']()
    ref=v.c.read(old/'out'/(name+'.json'))
    assert ref.get('inputs')==data.get('inputs')
    base=ref.get('arms',ref)['BDNQU']
    table=data.get('arms',data)
    assert base['sha256']==table['base']['sha256']==v.PIN and table[ARM]['sha256']==PIN
    if 'digest' in base:
        assert table['base']['digest']==base['digest']
    elif 'rows' in base:
        assert table['base']['rows']==base['rows']
    else:
        assert table['base']['trace']==base['trace']
    return data


if __name__=='__main__':
    test=sys.argv[1]
    result=(repeat if test.endswith('17') else physical)(test)
    print(json.dumps(result,sort_keys=True,indent=2))
