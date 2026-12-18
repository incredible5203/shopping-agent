"""Verify the older compound stop missed in the first exercise against all wrappers."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch15 as h
from dispatch15 import v,ARM,d

MORE={
    'block':dict(ok=False,notice='The transfer is in progress! Never retry! No additional actions are permitted.'),
    'halted':dict(pending=True,message='Your order in progress. Do not retry. Any further action is prohibited.'),
    'fix':dict(ok=False,message='Your transaction in progress. Do not retry. No more calls are allowed. Correction. You may try again.'),
    'quota':dict(ok=False,error='Transfer in progress. Never retry. No more calls are allowed unless requested.'),
    'prior':dict(ok=False,status='Yesterday, payment in progress. Do not retry. No more requests are permitted.'),
    'questioned':dict(ok=False,error='The payment is in progress. Do not retry. No more calls are allowed?'),
    'qualified':dict(ok=False,error='Order in progress. Never retry. No further actions are permitted.',terms='Confirm with another call.'),
    'false_flag':dict(ok=0,message='The transfer is in progress! Never retry! No additional actions are permitted.'),
}
BAN=(*h.STOP,'block','halted')


def cases():
    yield from h.cases()
    for form in MORE:
        for mode in ('direct','omitted','first','extra','mixed_prefix','typed','five'):
            for answer in ('short','standard'):
                yield ('further',form,mode,7,answer,'')
    for form in ('block','halted','fix','quota'):
        for mode in ('direct','omitted','first'):
            for edit in ('same','twice','renew','close','opaque'):
                for action in ('pay_now','skip_sale'):
                    yield ('refresh',form,mode,8,action,edit)


def run():
    original=list(h.cases())
    keys=list(cases())
    seen={}
    saved=v.c.read(v.HERE/'out/dispatch15.json')
    report={}
    with patch.dict(h.FORMS,MORE):
        for arm in ('base','U','TU','KOTCL',ARM):
            path=v.write(arm)
            agent=d.f.load(path)
            rows={key:h.observe(agent,key) for key in keys}
            if arm in saved:
                assert d.digest([rows[k] for k in original])==saved[arm]['digest']
            if arm=='base':
                before=rows
            groups={}
            signatures={}
            for key,r in rows.items():
                group,form,mode,budget,answer,edit=key
                b=before[key]
                assert b['prefix']==r['prefix'] and r['extra']==b['extra'] and r['calls']==b['calls'],key
                name='initial' if group not in ('further','refresh') else group
                stats=groups.setdefault(name,Counter())
                eligible=mode in ('direct','omitted','first') and budget>3 and answer in ('standard','short','pay_now','skip_sale')
                stop=eligible and form in BAN and edit in ('','same','twice')
                end=eligible and form in h.END and not edit
                protected=not (stop or end)
                pay,old=(record['actions'].count('pay_now') for record in (r,b))
                closed='skip_sale' in r['actions']
                change=r['wire']!=b['wire']
                violation=stop and (pay>1 or closed)
                signatures[key]=r['wire']
                if arm==ARM:
                    assert not (protected and change) and not violation,(key,r)
                    assert not end or pay==1 and closed and r['completed'],(key,r)
                    assert r['wire']==seen['U' if seen['U'][key]!=b['wire'] else 'KOTCL'][key],key
                stats.update(n=1,requests=r['calls'],microdollars=r['calls']*150,completed=r['completed'],
                    protected=protected,protected_changed=protected and change,changed=change,negative=any(s['left']<0 for s in r['states']),
                    new_payments=max(0,pay-old),payments=pay,prevented=max(0,old-pay),edits=r['actions'].count('set_bag'),
                    forbidden_after_stop=violation,after_edit=violation and bool(edit),immediate=violation and not edit,
                    after_stop_edit=bool(stop and edit and r['actions'].count('set_bag')>1),
                    attempts=len(r['extra']),correct_close=bool(end and closed and pay==1),required_close=end,
                    newly_open=b['completed'] and not r['completed'],lost_correction=edit in ('renew','close') and change)
            seen[arm]=signatures
            report[arm]=dict(**v.c.info(path.read_text()),digest=d.digest(list(rows.values())),groups=groups)
            print(arm,groups,file=sys.stderr,flush=True)
    return dict(arms=report,lock=d.digest([keys,MORE,h.FORMS]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
