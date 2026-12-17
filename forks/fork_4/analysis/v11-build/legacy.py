"""Preserve earlier ordinary and limited checkouts and the late-clock dispatch guards."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
sys.path.insert(0,str(HERE.parent/'v9-plan'))
import discriminate as d
import anatomy


def run():
    reference = v.c.read(HERE.parent/'v10-build/out/legacy.json')['source']
    results = {}
    for label,path in dict(base=CONTROL, **FILES).items():
        if label!='base':
            builder.actual(path)
        agent = d.f.load(path)
        assert path.samefile(agent.__file__)
        rows = {}
        for family,answer in [('ordinary','standard'),('existing','exact'),('limited','limited')]:
            for n in (3,4,8):
                for case in anatomy.OFFERS:
                    rows[f'{family}/{case}/{n}'] = anatomy.observe(agent,d.f,case,n,d.ANSWERS[answer])
        follow = {}
        with patch.dict(d.OUTCOMES, anatomy.OFFERS):
            for key,expected in reference['next_operation'].items():
                case,number = key.split('/')
                row = d.entry(agent,'standard',case,reported=int(number))
                names = [action['name'] for action in row['wire']] + row['attempted']
                assert names[:3]==['set_bag','contact_shopper','pay_now']
                assert row['state'][0]['held']==(expected=='held')
                assert names[3:]==([] if expected=='held' else [expected])
                follow[key] = 'held' if row['state'][0]['held'] else names[3]
        result = dict(sha256=agent.source_digest, episodes=len(rows), digest=d.digest(rows),
                      requests=sum(row['requests'] for row in rows.values()), next_operation=follow)
        assert result==dict(reference,sha256=v.PIN if label=='base' else plan.PIN)
        results[label] = result
    return results


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
