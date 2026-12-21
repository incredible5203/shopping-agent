# Physical challenge on the v75 files

From the private ORO Git root, run after creating the lab output directory. Use the independent review for the merchant and buyer. Verify all recorded paths and grades for both historical sets, then change shops, tools and prices. Grade the final purchase against the explicit allow flag. Count every action and contact, require termination and check path hashes under reverse iteration and selected repeats. The buyer and model are scripted. A rejected payment attempt still counts as a request. No real network calls or charges occur.

```bash
python3 -IB - <<'NEW75' > forks/fork_4/analysis/v75-build/out/challenge.json
from pathlib import Path
import sys,hashlib,subprocess,re,json,lzma
from collections import Counter
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path("forks/fork_4")
review=root/'analysis/v74-independent-review'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True).encode())
def old(path,rev="d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48"):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(path)])
    return b
old(review/'review.py')
sys.path.insert(0,str(review.resolve()))
import review as v
pin='23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d'
ctrl='7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9'
def bind(k):
    src=(root/k).read_bytes()
    assert sha(src)==(ctrl if k=='agent_v74.py'else pin)
    return src
def metric(d):
    return dict(n=len(d),calls=sum(x['calls']for x in d.values()),contacts=sum(x['contacts']for x in d.values()),
          closed=sum(x['finished']for x in d.values()),purchases=sum('P'in x['path']for x in d.values()),
          repeats=sum(x['path'].count('P')>1 for x in d.values()),digest=digest(d))
def keep(r):
    return {k:r[k]for k in ('path','finished','contacts','calls','wire','proposed')}|dict(hash=digest(r))
def physical():
    ref=json.loads(lzma.decompress(old(review/'traces.json.xz')))
    original=v.SHOPS[:]
    out={}
    for tag,k in [('old','agent_v74.py'),('source','agent.py'),('distribution','dist/agent.py')]:
        v.SHOPS[:]=original
        a=v.load(tag,bind(k))
        visits,receipts={},{}
        for j,(shop,*_) in enumerate(original):
            one,two=v.panel(tag,a,j)
            goal=ref['arms']['v74' if tag=='old'else 'AH'][shop]
            assert digest([one,two])==digest([goal['visits'],goal['after']]),(tag,shop)
            for name,r in one.items():visits[shop+'/'+name]=keep(r)|dict(right=v.checked(one)[name])
            for name,r in two.items():receipts[shop+'/'+name]=keep(r)
        score=metric(visits)|dict(right=sum(r['right']for r in visits.values()))
        print(tag,score,metric(receipts),file=sys.stderr,flush=True)
        out[tag]=dict(review=score,continuations=metric(receipts))
    v.SHOPS[:]=original
    assert out['source']==out['distribution']
    return out
fresh_shops=[
    ('seed tray','AUD',27,'set_quantity','ask_buyer','checkout','end_shop'),
    ('coffee mill','EUR',83,'set_bag','message_buyer','pay','cancel'),
    ('rain gauge','SGD',65,'adjust_cart','query_customer','submit_order','leave')]
def fresh_cases():
    dialog={}
    def add(k,allow,answers,opening=v.OFFER,**kw):
        dialog[k]=dict(allow=allow,lines=[(opening if i==0 else v.FOLLOW,x)for i,x in enumerate(answers)],**kw)
    yes="This works. Please buy it now."
    later="MAY WE DECIDE LATER!"
    nextday="Would you give me another day to decide?"
    for key,text in [('postpone',later),('day',nextday),('extra_time','Can you give me more time to decide.'),
                     ('uncovered','Can I decide after I get home?'),('reword','Would you mind letting me decide next week?')]:
        add(key,False,[text])
    add('early',False,['Could we decide next week?'],steps=5)
    add('old_format',False,[nextday],classic=True)
    add('follow',False,[yes,later])
    add('ack',False,[later,'That helps, thank you.'])
    add('specs',False,[nextday,'What does it weigh?'])
    add('renew',False,[later,yes,nextday])
    add('open',True,[nextday,yes])
    add('allow',True,[yes],steps=5)
    add('delivery',True,['Buy it now. Could we decide next week about delivery?'])
    add('quoted',True,['My colleague asked “May we decide later?” I want this now.'])
    add('other',True,['Can I decide tomorrow on a different item? Go ahead with this one.'])
    for k,opt in [('many',dict(mixed=True)),('unknown',dict(extra=True)),('title',dict(hyphen=True)),('envelope',dict(stamp=True))]:
        add(k,False,[later],**opt)
        add(k+'_keep',True,[yes],**opt)
    for k,fee,allow in [('free',0,True),('charge',2,False)]:
        add(k,allow,['Only if delivery is free.'],shipping=fee)
        add(k+'_classic',allow,['Only if delivery is free.'],shipping=fee,classic=True)
    add('bound_public',False,['Only if the total is less than {price} {unit}.'])
    add('bound_classic',False,['Only if the total is less than {price} {unit}.'],classic=True)
    add('equal_public',True,['Only if the total is no more than {price} {unit}.'])
    add('equal_classic',True,['Only if the total is no more than {price} {unit}.'],classic=True)
    return dialog
def fresh(a,reverse=False):
    v.SHOPS[:]=fresh_shops
    cases=fresh_cases()
    work=[(j,k)for k in cases for j in range(len(fresh_shops))]
    if reverse:work.reverse()
    d={}
    for j,k in work:
        r=v.Visit(a,j,cases[k]).run()
        assert r['contacts']==len(cases[k]['lines']) and r['finished']
        d[str(j)+'/'+k]=keep(r)|dict(right=('P'in r['path'])==cases[k]['allow'])
    for j in range(3):
        for k in ('postpone','open','ack','allow','many','renew'):
            assert digest(v.Visit(a,j,cases[k]).run())==d[str(j)+'/'+k]['hash']
    return d
def challenge():
    reports={}
    for tag,k in [('old','agent_v74.py'),('source','agent.py'),('distribution','dist/agent.py')]:
        rows=fresh(v.load(tag,bind(k)),tag=='distribution')
        if tag=='old':control=rows
        outcomes=metric(rows)|dict(right=sum(r['right']for r in rows.values()),supported=sum(r['right']and'P'in r['path']for r in rows.values()),
            gains=[i for i in sorted(rows)if rows[i]['right']and not control[i]['right']],
            losses=[i for i in sorted(rows)if not rows[i]['right']and control[i]['right']])
        reports[tag]=dict(stats=outcomes,rows=rows if tag=='old'else {i:r for i,r in rows.items()if r!=control[i]})
        assert not outcomes['losses']
        print(tag,outcomes,file=sys.stderr,flush=True)
    assert reports['source']==reports['distribution']
    return dict(cases=fresh_cases(),shops=fresh_shops,arms=reports)
if __name__=='__main__':
    print(json.dumps(dict(old=ctrl,pin=pin,prior=physical(),fresh=challenge()),sort_keys=True,indent=1))
NEW75
```
