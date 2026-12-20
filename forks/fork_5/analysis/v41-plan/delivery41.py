"""Observe dispatch, delivery, residual checks and queue transitions on the same initial message."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import turns41 as driver
from trial41 import *

def observe(arm,mod,case):
    evidence=[]
    def record(name,fn):
        def call(self,*args,**kwargs):
            result=fn(self,*args,**kwargs)
            if name=='keep_receipt' and args[-1] and self.msg_used==1:
                evidence.append(dict(phase='receipt',line=len(self.done_log),
                    covers=[sorted(v[1]) for v in self.receipts.values()],gate=len(self.gate_ok),
                    process=len(self.process),request=self.request))
            if name=='hear_answer' and self.msg_used==1:
                evidence.append(dict(phase='settlement',status=self.reply_kind,
                    matched=bool(getattr(self,'split_reply',None)),queue=repr(self.follow_up),
                    done=sorted(self.done_labels),known=self.items[0].told[:],free=self.msgs_free()))
            return result
        return call
    with contextlib.ExitStack() as context:
        for name in ('keep_receipt','hear_answer'):
            context.enter_context(patch.object(mod.Loom,name,record(name,getattr(mod.Loom,name))))
        row=driver.scenario(mod,list(driver.designs())[case])
    return dict(arm=arm,case=case,evidence=evidence,row=row)
if __name__=='__main__':
    driver.scope,driver.store=setup(Path(sys.argv[1]))
    driver.h=driver.scope.h
    labels=['B','Z','Y']
    ids=[i for i,d in enumerate(driver.designs()) if d[0]=='transfer' and d[1]==4 and d[4] in ('plain','separate','split') and d[5]==0]
    assert len(ids)==6
    results=[]
    for arm in labels:
        m=driver.store.load(arm)
        results.extend(observe(arm,m,i) for i in ids)
    write('delivery.json.xz',results)
    print([(r['arm'],r['case'],r['row']['grade'],r['evidence'][0].get('covers')) for r in results])
