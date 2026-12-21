"""Re-run the unchanged historical comparison after a failure in the native v24 control."""
from pathlib import Path
import json,sys
def join(q):
    r=q/'retained-verified'
    h=r/'history'
    failed=(h/'replay.err').read_text()
    assert 'original = R["replay"](native,ep,disk,rows,clock)'in failed and 'AssertionError'in failed
    assert [s for s in failed.splitlines()if s.endswith(' completed')]==[v+' completed'for v in ('v29','v27','v26','v25')]
    previous=(r/'history.log').read_text()
    successes=[s for s in previous.splitlines()if s.startswith('Completed ')]
    assert sorted(successes)==['Completed controls','Completed matrix','Completed preserve']
    for name in ('matrix','controls','preserve'):assert json.loads((h/f'{name}.json').read_bytes())
    assert (q/'repeat.log').read_text()=='Completed replay\n'
    assert (q/'repeat-replay.err').read_text().splitlines()==[v+' completed'for v in ('v29','v27','v26','v25','v24')]
    repeat=(q/'repeat-replay.json').read_bytes()
    report=json.loads(repeat)
    assert set(report['results'])=={'v29','v27','v26','v25','v24'}
    for t in report['results'].values():assert t['totals']['verified']['cases']==74
    assert not (h/'replay.json').stat().st_size
    (r/'history.log').rename(q/'first-history.log')
    (h/'replay.err').rename(q/'first-replay.err')
    (h/'replay.err').write_bytes((q/'repeat-replay.err').read_bytes())
    (h/'replay.json').write_bytes(repeat)
    (r/'history.log').write_text(''.join(k+'\n'for k in successes)+(q/'repeat.log').read_text())
if __name__=='__main__':join(Path(sys.argv[1]))
