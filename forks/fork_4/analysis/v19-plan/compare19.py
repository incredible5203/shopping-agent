"""Replay fixed v18 experiments with only the candidate files and treatment list changed."""
from pathlib import Path
import json
import re
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate19 as v
OLD=v.HERE.parent/'v18-plan'
sys.path.insert(0,str(OLD))
ARM='AMRLDUVIT'
SAVED=ARM+'SP'
TRIALS={
    'claims18':['A','M','AM','X'],
    'shipping18':['N','D','DU','LDU','DUV','I','DUVI'],
    'terms18':['R','L','RL','D','DUV','I','RLDUVI'],
    'notice18':['RLDUVI'],
}


def replay(name):
    file=OLD/(name+'.py')
    arms=['base',*TRIALS[name],ARM,SAVED]
    code,n=re.subn(r"    for arm in \('base'.*?\):","    for arm in "+repr(arms)+":",file.read_text())
    assert n==1
    code=code.replace("        path.write_text(raw)","        path=v.write(arm)\n        assert path.read_text()==raw")
    code=code.replace("        path.write_text(source)","        path=v.write(arm)\n        assert path.read_text()==source")
    env=dict(__file__=str(file),__name__='v19_comparison')
    exec(compile(code,str(file),'exec'),env)
    env.update(v=v,ARM=ARM,trial=v.variant)
    data=env['run']()
    reference=v.c.read(OLD/'out'/(name+'.json'))
    assert data['inputs']==reference['inputs']
    assert data['arms']['base']['rows']==reference['arms']['RFSTUZ']['rows']
    return data


def schedule(name):
    sys.path.insert(0,str(v.HERE.parent/'v16-plan'))
    import displays16 as h
    import answers16 as q
    import schedule18
    cases=dict(answers16=q.ANSWERS,variation=schedule18.MORE,displays16=None)[name]
    inputs=h.CASES.copy() if cases is None else {k:(q.PROPOSAL,True,x) for k,x in cases.items()}
    codes=['AM','R','RL','DUV','I','RI','S','SP',ARM,ARM+'S',SAVED]
    with patch.object(h,'v',v),patch.dict(h.CASES,inputs,clear=True),patch.object(sys,'argv',[name,*codes]):
        result=h.run()
    ref=v.c.read(OLD/'out/schedule18.json')[name]
    assert ref['inputs']==result['inputs']
    assert ref['arms']['RFSTUZ']['digest']==result['arms']['base']['digest']
    return result


if __name__=='__main__':
    name=sys.argv[1]
    print(json.dumps((replay if name in TRIALS else schedule)(name),sort_keys=True,indent=2))
