"""Execute a single arm on previously inspected, in-memory controls. No remote model imports."""
from pathlib import Path
import json
from hashlib import sha256
import sys

HERE = Path(__file__).resolve().parent
A = HERE.parent
sys.path[:0] = [str(A/'v2-eval/offline'), str(A/'v2-build'), str(A/'v2-plan')]
import compare as cmp
import paired
import preservation


def run(path,guards):
    digest = sha256(path.read_bytes()).hexdigest()
    results = cmp.collect(path,digest)
    panels = {}
    fixtures = [json.loads(s) for s in (A/'v2-eval/offline/paired.jsonl').read_text().splitlines()]
    for group,rows in results.items():
        history = [r for r in fixtures if r['panel']==group]
        for prior,row in zip(history,rows,strict=True):
            info,record = cmp.record(group,row)
            assert info==prior['fixture']
            if digest==cmp.SOURCES['v2'][1]:
                assert record==prior['v2'], (group,prior['index'])
            panels.setdefault(group,[]).append(record)
    assert sum(map(len,panels.values()))==523
    model = cmp.ca.sp.orders.load(path)
    cmp.ca.sp.orders.measure.agent = model
    stores = paired.invariance.run(model)
    model.time = cmp.ca.sp.review.Clock()
    recover = {mode+'_'+str(left):cmp.ca.sp.recover(model,mode,left) for mode,left in cmp.ca.RECOVERY}
    repriced = {k:cmp.ca.pr.run(model,k=='renewed') for k in ('stale','renewed')}
    out = dict(sha256=digest,panels=panels,extra=dict(stores=stores,recovery=recover,repriced=repriced))
    if guards:
        suites={suite:preservation.run(path,suite) for suite in preservation.SUITES}
        out['self_check']=preservation.audit(suites,suites)
        out['suites']=suites
    print(json.dumps(out,sort_keys=True))


if __name__=='__main__':
    run(Path(sys.argv[1]),'--guards' in sys.argv)
