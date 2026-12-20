"""Resume a stopped offline replay from the completed full-equality checks."""
from pathlib import Path
import re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise37 as run

def resume(name,log):
    run.source(name)
    known=run.order()+list(run.EXTRA)
    receipts={}
    for line in log.read_text().splitlines():
        # exercise37.replay checks the complete result and rereads the physical
        # source before returning to the parent which emits this receipt.
        m=re.fullmatch(re.escape(name)+r' (\w+) ([a-f0-9]{12})',line)
        if not m:continue
        k,token=m.groups()
        assert k in known and k not in receipts
        receipts[k]=token
    assert receipts and len(receipts)<len(known)
    missing=[k for k in known if k not in receipts]
    print('Completed before interruption',len(receipts),'pending',missing,flush=True)
    records=run.run(name,missing)
    for k,token in receipts.items():
        expected=run.digest(k,run.expected(k))
        assert expected['digest'].startswith(token),k
        records[k]=expected
    run.source(name)
    assert len(records)==len(known)==231
    dest=name.split('/')[0].replace('.py','')
    run.write(dest+'-resume.json',dict(sha256=run.SHA,source=name,completed=receipts,replayed=missing))
    run.write(dest+'-tests.json',dict(sha256=run.SHA,source=name,groups=records))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==run.ROOT
    resume(sys.argv[1],Path(sys.argv[2]))
