"""Check the frozen controls, regenerate tables and optionally execute every selected guard."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
import ledger11,probe11,report11,stores11,panel11,edges11,preserve11
from panel11 import FINAL
def check(name,data):
    if isinstance(data,str):
        assert (HERE/name).read_bytes()==data.encode(),name
    else:
        paid=read(name)
        if paid!=data:
            raise AssertionError((name,[k for k in set(paid)|set(data) if paid.get(k)!=data.get(k)][:10]))
    print('OK',name,flush=True)
def record(arm):
    value=read('preserved-guide.json' if arm==FINAL else 'preserved.json')
    assert set(value['checks'])==set(ex.SUITES)
    assert value['arm']==arm and value['comparison']['sha256']==sha(panel11.trial(arm).encode())
    assert value['comparison']['control']==pin()
    return value
def check_previous():
    case,trace=next((c,t) for _,c,t in p.trials() if c['task']=='t-974a153123')
    for arm,flag in [('v10','a$'),('BIS','a$r'),(FINAL,'a$')]:
        assert m.project(ex.load(panel11.trial(arm)),case,trace)==('clear',flag)
def main(full,workers):
    assert __debug__ and workers>=1
    print(pin(),flush=True)
    check('dependencies.json',dependencies())
    check_previous()
    for arm in ('BISRNQ',FINAL):record(arm)
    data,rows=report11.summarize()
    check('summary.json',data)
    check('effects.csv',rows)
    if full:
        subprocess.run([sys.executable,'-IB',str(HERE.parent/'v10-paid/verify.py')],check=True,cwd=ROOT,stdout=subprocess.DEVNULL)
        for fn in (ledger11.run,probe11.run):
            for name,obj in fn().items():check(name,obj)
        check('edges.json.xz',edges11.run())
        check('stores.json.xz',stores11.collect(workers))
        check('panel.json.xz',panel11.collect(workers))
        for arm in ('BISRNQ',FINAL):
            old=record(arm)
            assert old['comparison']==preserve11.compare(arm)
            assert old['checks']==preserve11.run(arm,workers)
    print('Verified',data['histories'],'trial histories and',data['pairs'],'paired rows',FINAL,flush=True)
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--full',action='store_true')
    args.add_argument('--workers',type=int,default=4)
    cfg=args.parse_args()
    main(cfg.full,cfg.workers)
