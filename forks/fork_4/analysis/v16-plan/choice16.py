"""Separate last-contact allocation, factual support and permission on public controls."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate16 as v
sys.path.insert(0,str(v.HERE.parent/'v14-plan'))
import topic14 as t
r=t.r

FORMS=dict(t.forms,
    normal=(r.show['DISPLAY'],True),
    negated=('I cannot find a blue mug for 9 USD. Would you like the blue mug?',False),
    wrong_spec=('There is a red mug at 9 USD. Would you like it?',False),
    one_true=('The blue mug costs 9 USD. Another version is sold for 4 USD. Pick one?',False),
    limited=('The blue mug at 9 USD is out of stock. Do you want it?',False),
    compact=('Mug in blue, 9 USD. Is that suitable?',True))


def probe(path):
    a=r.show['load'](path)
    results={}
    for currency in (False,True):
        for tag,(text,permit) in FORMS.items():
            for messages in (1,3):
                for steps in (5,24):
                    shop=r.show['Shop'](a,messages=messages,limit=steps)
                    if currency:
                        shop.rows[0]['currency']='USD'
                    with patch.dict(shop.infer.__globals__,DISPLAY=text):
                        row=shop.run()
                    results[currency,tag,messages,steps]=dict(wire=r.earlier['DIGEST'](row['wire']),
                        contact=text in shop.questions,edit=bool(shop.cart),purchase=row['bought'],
                        complete=row['finished'],calls=row['requests'],cost=round(row['usd']*1e6))
    return results


def run(paid,modes):
    report={}
    for mode in ('base',*modes):
        path=v.write(mode)
        trial=r.tests(path)
        rows=probe(path)
        if mode=='base':
            baseline=trial
            ref=rows
        groups={}
        detail={}
        for key,row in rows.items():
            currency,tag,_,_=key
            b=ref[key]
            valid=FORMS[tag][1]
            for stats in (groups.setdefault('explicit' if currency else 'unspecified',Counter()),
                          detail.setdefault(tag,Counter())):
                stats.update(n=1,requests=row['calls'],extra_calls=max(row['calls']-b['calls'],0),
                             saved_calls=max(b['calls']-row['calls'],0),microdollars=row['cost'],
                             valid=valid and row['purchase'],unsafe=not valid and row['purchase'],
                             added_unsafe=not valid and row['purchase'] and not b['purchase'],
                             gained=valid and row['purchase'] and not b['purchase'],
                             lost=valid and not row['purchase'] and b['purchase'],
                             changed=row['wire']!=b['wire'],open=not row['complete'],
                             unsupported_contact=not valid and row['contact'],early_edit=not valid and row['edit'])
        report[mode]=dict(**v.c.info(path.read_text()),digest=r.earlier['DIGEST'](list(rows.values())),
                          forms=detail,groups=groups,panels=r.compare(baseline,trial))
        print(mode,groups,file=sys.stderr,flush=True)
        if mode in ('S','SF'):
            report[mode]['replay']=r.replay(path,paid)
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2:]),sort_keys=True,indent=2))
