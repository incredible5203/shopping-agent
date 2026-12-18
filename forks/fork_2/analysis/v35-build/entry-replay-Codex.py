"""Re-run the retained studies and replace only the combined scratch input with the installed distribution."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PLAN=HERE.parent/'v35-plan'
FORK=HERE.parents[1]
PINS=runpy.run_path(str(HERE/'entry-Codex.py'))['PINS']
CONTROL=FORK/'agent_v34.py'
CURRENT=FORK/'dist/agent.py'


def pin(data):
    return dict(bytes=len(data),sha256=sha256(data).hexdigest())


def controls():
    checked={}
    for version,path in [('v34',CONTROL),('v35',CURRENT)]:
        check=pin(path.read_bytes())
        assert (check['bytes'],check['sha256'])==PINS[version]
        checked[version]=check
    assert json.loads(CONTROL.with_suffix('.json').read_bytes())['artifact']==checked['v34']
    assert CURRENT.read_bytes()==(FORK/'agent.py').read_bytes()
    return checked


def replay():
    results=controls()
    reports=results['reproduced']={}
    def call(stem,*args):
        return subprocess.check_output([sys.executable,'-IB',str(PLAN/(stem+'-Codex.py')),*map(str,args)])
    def compare(stem,*args):
        actual=call(stem,CONTROL,*args)
        assert actual==(PLAN/(stem+'-Codex.json')).read_bytes(),stem
        reports[stem]=pin(actual)
        return json.loads(actual)
    with TemporaryDirectory() as work:
        tmp=Path(work)
        compare('stock-joint',tmp/'planned')
        candidate=tmp/'qasec.py'
        candidate.write_bytes(CURRENT.read_bytes())
        assert candidate.read_bytes()==(tmp/'planned/qasec.py').read_bytes()
        for suite in ['entry-store','entry-pressure','entry-scope']:
            compare(suite)
        protected=json.loads(call('entry-verify'))
        combined=compare('entry-joint',candidate)['arms']['combined']
        results['correct']={k:dict(frozen=number,installed=combined[k]['correct'],
                                 changed_clean=len(combined[k]['protected']),
                                 changed_from_restricted_pair=len(combined[k]['changes_against_pending']))
                            for k,number in protected.items()}
        assert candidate.read_bytes()==CURRENT.read_bytes()
        assert controls()=={k:results[k] for k in ('v34','v35')}
    return results


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions.')
    if hasattr(os,'sched_getaffinity'):
        os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
    print(json.dumps(replay(),indent=1))
