"""Check both open v18 build suites against the actual recorded episodes."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy20 import ARM,PIN,v
old=v.HERE.parent/'v18-build'
sys.path.insert(0,str(old))
import shopper as s
import closing


def run(name):
    h=dict(shopper=s,closing=closing)[name]
    record=v.c.read(old/'out'/(name+'.json'))
    files={label:v.write(ARM) for label in ('source','distribution')}
    # Both original labels refer to the same disposable bytes here.
    def trial(path):
        assert path==files['source'] and v.c.info(path.read_text())['sha256']==PIN
    with patch.multiple(s,CONTROL=v.write('base'),FILES=files,actual=trial):
        result=json.loads(json.dumps(h.run()))
    assert result['inputs']==record['inputs']
    arms=result['arms']
    assert arms['base']['sha256']==v.PIN
    arms[ARM]=arms.pop('source')
    assert arms.pop('distribution')==arms[ARM]
    assert arms[ARM]['rows']==arms['base']['rows']
    prior=v.c.read(v.HERE.parent/'v19-plan/out'/(name+'.json'))['arms']['AMRLDUVIT']
    for code,row in arms.items():
        row['digest']=s.digest(row.pop('rows'))
        assert row['digest']==prior['digest']
    return result


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
