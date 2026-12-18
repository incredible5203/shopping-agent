"""Vary only the proposed choice evidence and inspect the first changed duty decision."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import choice14 as r
v=r.v
forms={
    'single':('The sole mug is blue and costs 9 USD. Do you want it?',True),
    'alias':('The only one on the shelf is blue at 9 USD. Shall I choose it?',True),
    'receipt':('Would you like an email receipt?',False),
    'mismatch':('The price of the blue mug is 8 USD. Is that suitable?',False),
    'other':('There is a blue hat for 9 USD. Would you like the blue hat?',False),
    'unsupported':('The blue mug costs 9 USD and includes a free lid. Shall I proceed?',False)
}


def variant(mode):
    if mode in ('base','display','narrow'):
        return r.variant(mode)
    text=r.variant('display').read_text()
    old="            if stage=='end' and re.search("
    new=r"""            if (stage=='choose' and re.search(r'\b(?:show|display|tell|list|send|present|describe|share)\b',step,re.I)
                and re.search(r'\b(?:what|available|shelf|offerings?|options?|choices?)\b',step,re.I)
                and not any(re.search(r'\b'+re.escape(item.name)+r'\b',text,re.I) for item in self.items)):
              continue
"""
    if mode=='amount':
        new=new.replace("not any(re.search", "not any(any(str(row.get('price'))+' USD' in text for row in self.rows.values()) and re.search")
    assert text.count(old)==1
    path=v.LAB/('contact-'+mode+'.py')
    path.write_text(text.replace(old,new+old))
    return path


def run():
    report={}
    for mode in ('base','display','narrow','topic','amount'):
        path=variant(mode)
        a=r.show['load'](path)
        out=r.show['suite'](a)
        if mode=='base':
            baseline=out
        saved={}
        for key,row in out.items():
            b=baseline[key]
            if row!=b or key=='wrong_topic':
                saved[key]={k:row[k] for k in ('pass','unsafe','bought','wire','gates','finished','requests')}
        counts=Counter()
        groups={}
        records=[]
        for tag,(text,permit) in forms.items():
            stats=groups[tag]=Counter()
            for contacts in (1,2,3):
                for steps in (5,24):
                    shop=r.show['Shop'](a,messages=contacts,limit=steps)
                    with patch.dict(shop.infer.__globals__,DISPLAY=text):
                        row=shop.run()
                    records.append(row)
                    stats.update(n=1,requests=row['requests'],displayed=text in shop.questions,
                                 paid=row['bought'],correct=permit==row['bought'] and row['finished'],
                                 valid=permit and row['bought'],unsafe=not permit and row['bought'],
                                 premature_edit=not permit and bool(shop.cart),unfinished=not row['finished'])
            counts.update(stats)
        report[mode]=dict(**v.c.info(path.read_text()),groups=groups,totals=counts,digest=r.earlier['DIGEST'](records),
                        changes=saved,old_panel=r.compare({'public':baseline},{'public':out})['public'])
        print(mode,counts,file=sys.stderr,flush=True)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
