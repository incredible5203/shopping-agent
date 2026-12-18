"""Control the order of the first two parallel calls without changing replies or grading."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
import tempfile
from threading import Event
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import FILES,CONTROL,HERE,plan,v

sys.path.insert(0,str(HERE.parent/'v7-plan'))
import trials
from interactions import digest
suite=runpy.run_path(str(trials.HERE/'choice/probe.py'))


def exercise(path,first):
    a=suite['prior']['load'](path)
    assert path.samefile(a.__file__)
    run=a._ModelLane.carry
    timeouts=[]
    def carry(lane,ticket):
        if ticket.kind not in ('brief','forbid'):
            return run(lane,ticket)
        signal=lane.__dict__.setdefault('_first_completed',Event())
        if ticket.kind!=first and not signal.wait(5):
            timeouts.append(ticket.kind)
        try:
            return run(lane,ticket)
        finally:
            if ticket.kind==first:
                signal.set()
    with patch.object(a._ModelLane,'carry',carry):
        result={'choice':suite['prior']['suite'](a),'supplement':suite['supplemental'](a)}
    assert not timeouts
    return result


def compare(path):
    standard=exercise(path,'forbid')
    reverse=exercise(path,'brief')
    reference=v.c.read(trials.HERE/'interactions.json')['v6']
    report={}
    for k,rows in standard.items():
        initial=reference[k]
        assert digest(rows)==initial['digest'] and len(rows)==initial['n'],k
        stats=Counter()
        for case,row in rows.items():
            other=reverse[k][case]
            assert row['phases'][:2]==['forbid','brief']
            assert other['phases'][:2]==['brief','forbid']
            assert row==dict(other,phases=row['phases']) and row['phases'][2:]==other['phases'][2:]
            stats.update(n=1,passed=row['pass'] is True,requests=row['requests'],
                         sent_changes=row['wire']!=other['wire'],cost_changes=row['usd']!=other['usd'],
                         outcome_changes=row['pass']!=other['pass'])
        assert stats['passed']==initial['passed'] and digest(reverse[k])!=initial['digest']
        report[k]=dict(standard=digest(rows),reverse=digest(reverse[k]),**stats)
    return report


def run():
    trials.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=trials.TMP) as tmp:
        earlier=trials.write('v6',Path(tmp))
        data={}
        for label,path in dict(v6=earlier,v14=CONTROL,**FILES).items():
            if label in FILES:
                builder.actual(path)
            data[label]=compare(path)
            assert data[label]==data['v6']
            print(label,'matched the original and the reversed schedule',file=sys.stderr,flush=True)
    return data


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
