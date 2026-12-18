"""Separate last-contact allocation, factual support and permission on public controls."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy15 import v,ARM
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


def variant(mode):
    if mode in ('base',ARM):
        return v.write(mode)
    with patch.object(r,'v',v):
        text=r.variant('narrow').read_text()
    if mode!='reserve':
        old="if (not future and len(self.process)==1"
        text=v.swap(text,old,"if (self.msg_used+1==self.msg_limit and not future and len(self.process)==1")
        text=v.swap(text,"and needed[0]['messages']==1","and needed[0]['messages']==1 and needed[0].get('reply') is False and not self.choice_fields(needed[0])")
    if mode in ('facts','currency'):
        # Stronger than substring evidence. Require one available item and match every quoted number.
        old="            if stage=='end' and re.search("
        check=r"""            if (stage=='choose' and len(self.items)==1 and len(self.process)==1 and p.get('reply') is False
                and re.search(r'\b(?:show|display|tell|list|send|present|describe|share)\b',step,re.I)):
              note=text.partition("message to the shopper ")[2]
              offered=[row for row in self.rows.values() if type(row.get('stock')) is int and row['stock']>0]
              if len(offered)!=1:continue
              row=offered[0]
              if not (isinstance(row.get('title'),str) and row['title'].casefold()==self.items[0].name.casefold()
                  and re.search(r'\b'+re.escape(row['title'])+r'\b',note,re.I)
                  and type(row.get('price')) in (int,float)
                  and re.findall(r'\d+(?:\.\d+)?',note)==[str(row['price'])]
                  and isinstance(row.get('color'),str) and re.search(r'\b'+re.escape(row['color'])+r'\b',note,re.I)):continue
"""
        if mode=='currency':
            check+=r"""              if not (isinstance(row.get('currency'),str) and re.search(r'\b'+re.escape(row['currency'])+r'\b',note,re.I)):continue
"""
        text=v.swap(text,old,check+old)
    path=v.LAB/('duty-'+mode+'.py')
    path.write_text(text)
    return path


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
        path=variant(mode)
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
        if mode not in ('base',ARM):
            report[mode]['replay']=r.replay(path,paid)
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2:]),sort_keys=True,indent=2))
