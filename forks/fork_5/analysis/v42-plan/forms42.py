"""Surface markers on visible disclosures. Counts can overlap and do not determine their meaning."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import field41 as field
RULES={
    'digit':r'\d',
    'measure':r"(?<![A-Za-z'’])(?:cm|mm|met(?:er|re)s?|centimet(?:er|re)s?|millimet(?:er|re)s?|inches|inch|feet|ft|m|kg|g|kilograms?|grams?|gb|mb|tb|mhz|ghz|watts?|w|mah|lit(?:er|re)s?|ml|volts?|hz|lbs?|oz|hours?)\b",
    'bound':r'\b(?:at least|at most|no (?:more|less|higher|lower|shorter|longer|fewer|smaller|bigger) than|minimum|maximum|under|over|or (?:more|less|above|below|higher|lower|better))\b',
    'page':r'\b(?:page|listing|seller|link|product page|catalogue|catalog|storefront)\b',
    'relation':r'\b(?:same as|different (?:from|than)|compatible|fit alongside|pairs? with|match(?:es|ing)?|higher than|lower than|larger than|smaller than|more than|less than|defer(?:s|red)? to|depends on)\b',
    'negative_word':r"\b(?:not|no|never|unless|except|without|nothing|won[’']t|don[’']t|can[’']t)\b",
}
def scan():
    actual=iter(rows('public.csv'))
    data=[]
    for n in (57,58,59):
        for pos,ep in enumerate(field.prior.feed(n)):
            for event in ep['interaction']:
                if not event.get('shopper_message'):continue
                answer=event['shopper_message'].strip()
                r=next(actual)
                assert r['digest']==sha(answer.encode())[:20] and int(r['episode'])==pos and int(r['race'])==n
                if r['category']!='disclosure':continue
                _,topics=field.prior.form(event['message'])
                literal=int(bool(topics) and any(re.search(r'\b'+re.escape(z)+r'\b',answer,re.I) for z in topics))
                data.append(dict(race=n,world=r['world'],episode=pos,step=r['step'],digest=r['digest'],form=r['form'],
                    after=r['after'],shape=r['shape'],words=len(answer.split()),literal_topic=literal,
                    **{k:int(bool(re.search(p,answer,re.I))) for k,p in RULES.items()}))
    assert next(actual,None) is None
    return data
if __name__=='__main__':
    data=scan()
    assert len(data)==351 and sum(int(r['after']) for r in data)==68
    write('forms.csv',table(data))
    for k in ('all','after'):
        print(k,{j:sum(int(r[j]) for r in data if k=='all' or int(r[k])) for j in ('shape','literal_topic',*RULES)})
