"""Reconcile available raw historical checks after a reader abort. Never mark an incomplete run complete."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'v8-build'


def measure(source):
    eligible=runpy.run_path(str(HERE.parent/'v12-build/history.py'))['eligible']
    pin=eligible(source)
    raw=Path((source.parent/'suite.log').read_text().splitlines()[0])
    result=json.loads((raw/'result.json').read_bytes())
    assert result['sha256']==pin==sha256((raw/'candidate.py').read_bytes()).hexdigest()
    programs=json.loads((raw/'programs.json').read_bytes())
    sys.path.insert(0,str(OLD))
    reader=runpy.run_path(str(OLD/'regression_suite.py'))
    folder=raw/'mirror'/reader['D']/'out'
    assert all(sha256((folder/name).read_bytes()).hexdigest()==r['output'] for name,r in programs.items())
    incomplete=sorted(k for k,v in programs.items() if v['status'])
    assert bool(result['complete'])==bool(not incomplete)
    checks=reader['checks'](folder,False)
    failures=[k for k,v in checks.items() if not v]
    sizes={}
    for name in ['checks_v6.out','b_fixtures_check.out']:
        lines=(folder/name).read_text().splitlines()
        sizes[name]=[s for s in lines if s.startswith(('BAD','passed'))]
    if result['complete']:
        assert checks==json.loads((raw/'suite.json').read_bytes())['checks']
    return dict(sha256=pin,complete=result['complete'],programs=len(programs),incomplete=incomplete,
                available_output_only=bool(incomplete),checks=checks,failures=failures,
                programs_sha256=sha256((raw/'programs.json').read_bytes()).hexdigest(),
                partial_fixture_outputs=sizes)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(measure(Path(sys.argv[1]).resolve()),indent=2))
