"""Independent negative controls. Check the effect of suppressing repeats without reading the outcome."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy19 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v10-plan'))
import probes


def trial(kind):
    raw=v.variant(ARM)
    if kind=='base':
        return raw
    expression={'cart':'self.cart_lines.copy()','key':'self.order_key()'}[kind]
    line="      if order and getattr(self,'free_delivery',None):"
    raw=v.swap(raw,line,f"""      if order and getattr(self,'previous_try',None)=={expression}:
        return self.blocked('order already attempted')
"""+line)
    line='      data = self.env.call(name, args)'
    return v.swap(raw,line,f"""      if name==buy and order:self.previous_try={expression}
"""+line)


def run():
    report={}
    for kind in ('base','cart','key'):
        raw=trial(kind)
        with patch.object(v,'base',lambda:raw),patch.object(probes,'v',v):
            path=v.write('base',folder=v.LAB/('retry-'+kind))
            a=probes.d.f.load(path)
            with patch.dict(probes.d.OUTCOMES,probes.RECEIPTS):
                rows={k:probes.observe(a,k) for k in probes.cases()}
            if kind=='base':
                before=rows
            entry=probes.summarize('base',rows,before)
            assert entry['sha256']==a.source_digest
            report[kind]=entry
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
