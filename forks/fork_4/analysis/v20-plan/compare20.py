"""Replay fixed v18 experiments with only the candidate files and treatment list changed."""
from pathlib import Path
import json
import re
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate20 as v
OLD=v.HERE.parent/'v18-plan'
sys.path.insert(0,str(OLD))
from anatomy20 import ARM
TRIALS={'claims18','shipping18','terms18','notice18'}


def replay(name):
    file=OLD/(name+'.py')
    arms=['base','ACMFD','TXBR',ARM]
    code,n=re.subn(r"    for arm in \('base'.*?\):","    for arm in "+repr(arms)+":",file.read_text())
    assert n==1
    code=code.replace("        path.write_text(raw)","        path=v.write(arm)\n        assert path.read_text()==raw")
    code=code.replace("        path.write_text(source)","        path=v.write(arm)\n        assert path.read_text()==source")
    env=dict(__file__=str(file),__name__='v20_comparison')
    exec(compile(code,str(file),'exec'),env)
    env.update(v=v,ARM=ARM,trial=v.variant)
    data=env['run']()
    reference=v.c.read(v.HERE.parent/'v19-plan/out'/(name+'.json'))
    assert data['inputs']==reference['inputs']
    assert data['arms']['base']['rows']==reference['arms']['AMRLDUVIT']['rows']
    return data


def schedule(name):
    sys.path.insert(0,str(v.HERE.parent/'v16-plan'))
    import displays16 as h
    import answers16 as q
    import schedule18
    cases=dict(answers16=q.ANSWERS,variation=schedule18.MORE,displays16=None)[name]
    inputs=h.CASES.copy() if cases is None else {k:(q.PROPOSAL,True,x) for k,x in cases.items()}
    codes=['ACMFD','TXBR',ARM]
    with patch.object(h,'v',v),patch.dict(h.CASES,inputs,clear=True),patch.object(sys,'argv',[name,*codes]):
        result=h.run()
    ref=v.c.read(v.HERE.parent/'v19-plan/out'/(name+'.json'))
    assert ref['inputs']==result['inputs']
    assert ref['arms']['AMRLDUVIT']['digest']==result['arms']['base']['digest']
    return result


if __name__=='__main__':
    name=sys.argv[1]
    print(json.dumps((replay if name in TRIALS else schedule)(name),sort_keys=True,indent=2))
