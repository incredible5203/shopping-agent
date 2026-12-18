"""Repeat the last-contact counterexample and isolate the effect of scheduling one message."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy20 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v19-plan'))
import contact19 as h
import candidate19 as old


def make(code):
    if code in ('base',ARM):
        return v.write(code)
    with patch.object(old,'base',lambda:v.variant(ARM)):
        raw=old.variant('S' if code=='reserve' else 'SP')
    if code=='one':
        raw=v.swap(raw,"if self.msg_limit==self.msg_used+1 and self.display_row()",
                    "if self.msg_limit==self.msg_used+1==1 and self.display_row()")
    with patch.object(v,'base',lambda:raw):
        return v.write('base',folder=v.LAB/('schedule-'+code))


def run():
    report={}
    keys=[(k,m,n) for k,(early,_,_) in h.CASES.items() for m in ((2,3) if early else (1,2,3)) for n in (22,30)]
    for code in ('base',ARM,'reserve','positive','one'):
        a=h.s.api['load'](make(code))
        rows={}
        totals=Counter()
        if code=='base':
            base=rows
        for key in keys:
            k='/'.join(map(str,key))
            x=rows[k]=h.one(a,key)
            b=base[k]
            valid=x['valid']
            totals.update(n=1,supported=valid and x['bought'],unsupported=not valid and x['bought'],
                lost=valid and b['bought'] and not x['bought'],gained=valid and x['bought'] and not b['bought'],
                complete=x['complete'],edits=not valid and x['edit'],changed=x['wire']!=b['wire'],
                new_unsafe=not valid and x['bought'] and not b['bought'],
                extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        report[code]=dict(totals=totals,sha256=a.source_digest,digest=h.s.digest(rows),
                          rows=rows if code=='base' else {k:r for k,r in rows.items() if r!=base[k]})
    ref=v.c.read(v.HERE.parent/'v19-plan/out/contact19.json')
    lock=h.s.digest([keys,h.CASES,h.s.FAN,h.s.OFFER])
    assert lock==ref['inputs'] and report['base']['digest']==ref['arms'][h.ARM]['digest']
    return dict(arms=report,inputs=lock)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
