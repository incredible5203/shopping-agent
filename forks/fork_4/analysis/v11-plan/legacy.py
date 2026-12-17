"""Reapply the exact earlier checkout grading without updating the old baseline."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy11 import ARM, PIN, v
sys.path.insert(0,str(v.HERE.parent/'v10-plan'))
import probes
import replay


def prior():
    with patch.object(probes,'v',v):
        result=probes.run(['P','AED','V','PAED','AECD','PAECDR','PAECDV',ARM])
    assert result['base']['digest']==v.c.read(v.HERE.parent/'v10-plan/out/typed.json')['KNFA']['digest']
    return result


def repeat():
    with patch.multiple(replay, v=v, ARM=ARM, PIN=PIN):
        bills=replay.new_holds()
        with patch.object(replay.d,'v',v),patch.object(replay.late,'v',v):
            m=replay.d.run([ARM])
            l=replay.late.run(['base',ARM])
        with patch.object(replay.holds,'v',v),patch.multiple(replay.holds.anatomy9,ARM=ARM,PIN=PIN):
            held=replay.holds.run()
        sched=replay.economy.exercise({'base':v.write('base'), ARM:v.write(ARM)})
    for k in ('base',ARM):
        m[k].pop('examples')
        l[k].pop('example')
    return dict(sha256=PIN, new=bills, retained=dict(matrix=m,late=l,previous_holds=held,schedule=sched))


if __name__=='__main__':
    print(json.dumps({'prior':prior,'repeat':repeat}[sys.argv[1]](),sort_keys=True,indent=2))
