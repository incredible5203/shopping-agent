"""Check both open v18 build suites against the actual recorded episodes."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy19 import ARM,PIN,v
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
    assert arms['base']['rows']==record['arms']['source']['rows']
    assert arms['base']['sha256']==v.PIN
    arms[ARM]=arms.pop('source')
    assert arms.pop('distribution')==arms[ARM]
    expected=json.loads(json.dumps(arms['base']['rows']))
    advances=[]
    if name=='shopper':
        for k,r in expected.items():
            if r['wire'][1]==['ask',dict(message=s.SHORT)]:
                advances.append(k)
                for step in r['steps'][1:]:
                    assert step['subject'][0]==1
                    step['subject'][0]=2
        assert arms[ARM]['boundaries']==dict(arms['base']['boundaries'],consecutive_short=[False,True])
    assert arms[ARM]['rows']==expected
    result['advanced']=advances
    for code,row in arms.items():
        row['digest']=s.digest(row.pop('rows'))
    return result


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
