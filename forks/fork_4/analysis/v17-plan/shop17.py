"""Reproduce the v16 physical shop record, then isolate the two mechanisms."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy17 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v16-build'))
import fresh as f


def run():
    old=v.c.read(v.HERE.parent/'v16-build/out/fresh.json')
    keys=[('show',case,n) for case in f.SHOW for n in (3,4,6,16)]
    keys+=[('stock',case,n) for case in f.CASES for n in (5,8,21)]
    lock=f.digest([keys,f.SHOW,f.REPLIES,f.POLICY,f.LOSS,f.RESTORED])
    assert old['inputs']==lock
    report={}
    for arm in ('base','G','L','B','DNQU',ARM):
        a=f.r.show['load'](v.write(arm))
        rows={'/'.join(map(str,k)):f.episode(a,k) for k in keys}
        if arm=='base':
            base=rows
            assert rows==old['arms']['source']['rows']
        totals={}
        changes={}
        for name,x in rows.items():
            kind,case,cap=name.split('/')
            b=base[name]
            target=case in ('unit','wrong','absence','stale','twice','alternate','counter')
            valid=case in ('correct','rounded','alias','discount','automatic','correction','terms','lookup','new_stock')
            changed=x['wire']!=b['wire']
            if changed:
                changes[name]=dict(before=b,after=x)
            t=totals.setdefault(kind,Counter())
            t.update(n=1,changed=changed,protected_changes=not target and changed,
                unsupported=target and x['bought'],supported=valid and x['bought'],
                lost=valid and b['bought'] and not x['bought'],extra=max(0,x['requests']-b['requests']),
                saved=max(0,b['requests']-x['requests']),completed=x['finished'],new_open=b['finished'] and not x['finished'],
                contacts=x['contacts'],requests=x['requests'],microdollars=x['microdollars'],
                text_changed=x['questions']!=b['questions'],new_order=x['bought'] and not b['bought'],
                withdrawn_paid=case=='withdraw' and x['bought'])
        print(arm,totals,list(changes),file=sys.stderr,flush=True)
        report[arm]=dict(groups=totals,changes=changes,digest=f.digest(rows),**v.c.info(v.variant(arm)))
    return dict(arms=report,inputs=lock)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
