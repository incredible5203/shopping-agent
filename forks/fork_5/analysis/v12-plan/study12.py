"""Matched entrypoint and branch probes for the v11 review. Only synthetic transports."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lzma
from collections import Counter
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from control12 import base, check, HERE
from trial12 import variant
from panels12 import SELECTED
import additions6, controls6, extra11
from stores11 import Store, RAW, SIMPLE, CASES

# Vary the proposed text without varying the store reply. The name controls use
# another catalog, shopper, currency, number of units and tool vocabulary.
PROPOSALS = {
    'base': 'Your cart totals 16.00 GBP. Can I submit the order? Reply yes to proceed.',
    'short': 'The order totals 16 GBP. Shall I place this order?',
    'wrong': 'The order totals 18 GBP. Shall I place this order?',
    'fx': 'This basket totals 16 CAD. May I submit this order now?',
    'second': 'This basket totals 16 GBP. May I submit this order and add insurance?',
    'late': 'This basket totals 16 GBP. Shall I place the order tomorrow?',
    'zero': 'Your cart totals 0 GBP. Can I place this order?',
    'foreign': 'Will you approve the order for 16 EUR?',
    'excess': 'Will you approve the order for 16 GBP and renew automatically?',
    'wrong-count': 'Do you approve this order of 1 notebook for 16 GBP?',
    'mismatch': 'Will you approve the basket for a total of 11.50 GBP?',
    'pass': 'Will you approve the basket for a total of 16.00 GBP?',
    'plain': 'Do you approve this order at 16 GBP?',
    'typo': 'Do you approve this order at 15 GBP?',
    'hint': 'Which finish would you like?',
    'together': 'Would you approve the basket for 16 GBP plus a service contract?',
    'add': 'Can you approve this cart and start a monthly subscription?',
}
BANS = {
    'ask': 'Never ask me to approve this basket.',
    'confirm': 'Do not contact me to confirm my purchase.',
    'before': 'Please do not ask me for my consent before paying.',
    'specific': 'Do not ask me to approve the order.',
    'address': 'Do not ask me to approve the address.',
    'unless': 'Do not contact me unless you need approval.',
    'quote': 'A colleague wrote “Do not ask me to approve the order.”',
    'negative': 'Do not pay without my approval.',
    'omitted': 'Do not ask me to approve the order.',
    'no-me': 'Do not ask for my approval.',
}
NAMES = {
    'same': 'Would you approve the order for one pendant lamp costing 12 EUR?',
    'wrong': 'Would you approve the order for one wall lamp costing 12 EUR?',
    'wrong-quantity': 'Would you approve the order for two pendant lamps costing 12 EUR?',
    'wrong-charge': 'Would you approve the order for one pendant lamp costing 19 EUR?',
    'extra': 'Would you approve the order for one pendant lamp and a subscription costing 12 EUR?',
    'no-money-wrong': 'Would you approve the order for one wall lamp?',
    'no-money-wrong-count': 'Would you approve the order for two pendant lamps?',
    'no-money': 'Would you approve the order for one pendant lamp?',
}
TERMS = {
    'hard': ('It must use cotton thread.', {}),
    'unmatched': ('It must use cotton thread.', {'thread':'nylon'}),
    'positive': ('It must use cotton thread.', {'thread':'cotton'}),
    'other': ('It must use cotton thread.', {'material description':'cotton thread'}),
    'contra': ('It must use cotton thread.', {'material description':'cotton thread','incompatible with':'cotton thread'}),
    'marketing': ('It must use cotton thread.', {'advertisement':'cotton thread'}),
    'scope': ('Only the box must use cotton thread.', {'thread':'nylon'}),
    'negative': ('It must not use cotton thread.', {'thread':'nylon'}),
    'prefer': ('I prefer cotton thread if available.', {'thread':'nylon'}),
    'waived': ('It must use cotton thread. Actually any thread is fine.', {'thread':'nylon'}),
    'ellipsis': ('Cotton thread, please.', {'thread':'nylon'}),
    'elliptic-ok': ('Cotton thread, please.', {'thread':'cotton'}),
    'elliptic-missing': ('Cotton thread, please.', {}),
    'missing-then': ('It must use cotton thread. Send at most 1 message.', {}),
    'both': ('It must use cotton thread. Cotton thread, please.', {'thread':'nylon'}),
    'different': ('It must use cotton thread. Linen thread, please.', {'thread':'linen'}),
    'alias': ('It must use cotton thread.', {'Thread':'cotton'}),
    'empty': ('It must use cotton thread.', {'thread':''}),
    'contradict': ('It must use cotton thread.', {'thread':'nylon','material description':'cotton thread'}),
    'negated-banner': ('It must use cotton thread. Actually any thread is fine. You may send at most 2 messages.', {'thread':'nylon'}),
    'suffix-ok': ('It must use cotton thread. You may send at most 2 messages.', {'thread':'cotton'}),
    'suffix-bad': ('It must use cotton thread. You may send at most 2 messages.', {'thread':'nylon'}),
    'suffix-conditional': ('If I also need a bag, it must use cotton thread. Send at most 1 message.', {'thread':'nylon'}),
    'politeness': ('Quick checkout, please.', {}),
    'unconditional': ('No delays, please.', {}),
    'explicit': ('Category "notebooks" with "thread" exactly "cotton". It must use cotton thread.', {'material description':'cotton thread'}),
}
ARMS = ['v11','R','F','G','B','V','W','RJ','RJW','RJWS','RJWK','RJWT','RJWTB','RFGBWEN','RJWSBEN','RJWTBEP','RJH','BU','RJHWTBU','RJHWTBUEPI','RJHWTLBU','RJHWTLBUG',SELECTED]
PROPS = ['v11','M','E','N','P','EM','EN','EP','I','EPI','EPIX','RJWTB','RJWTBEP','RJHWTBU','RJHWTLBU',SELECTED]

def entry(a, obj, key, trace=False):
    log=[]
    def profile(f,ev,val):
        if ev=='return' and f.f_code.co_filename=='<plan>' and f.f_code.co_name in (
                'approval_context','simple_permission','approval_barred','gate_message','quote_matches',
                'keep_receipt','prove_duties','field_issue','reconsider_edit','dispatch_issue','refresh_before_pay'):
            q=f.f_locals['self']
            log.append([f.f_code.co_name,q.step,q.msg_used,q.billed,str(val)[:140]])
    old=sys.getprofile()
    if trace:sys.setprofile(profile)
    try:
        row=base.w.run(a,key,factory=lambda *args:obj)
    finally:
        if trace:sys.setprofile(old)
    assert row['end'] and len(row['terminal'])==1 and row['steps']<=obj.view['max_steps'],(key,row)
    return dict(row,query=obj.view['query'],brief=obj.brief,proposal=getattr(obj,'message11',None),methods=log)

def contact(a,kind,text):
    obj=Store(a,'literal')
    obj.view['query']+=' Do not ask me to approve the order.'
    if kind=='clear':
        obj.view['query']=obj.view['query'].replace(RAW,'')
    if kind in ('clear','conflict'):
        obj.brief['process']=[]
    q=a.Loom(obj.question)
    q.roles=dict(obj.brief['roles'])
    q.brief=deepcopy(obj.brief)
    q.read_items(q.brief)
    q.read_limits(q.brief)
    base.d.p.Proxy.target=obj.route
    if kind=='direct':
        q.act(q.roles['ask'],{'message':text})
    else:
        q.send([(1,'',text)],1)
    return dict(actions=obj.actions,contacts=obj.contacts,hold=q.dispatch_hold,
                used=q.msg_used,steps=q.step,proof=[sorted(v[1]) for v in q.receipts.values()])

def stores(a):
    rows={}
    for label in ('literal','ordinary'):
        for k,text in PROPOSALS.items():
            obj=Store(a,label)
            obj.message11=text
            rows[label+'/'+k]=entry(a,obj,k,True)
    for k,clause in BANS.items():
        obj=Store(a,'literal')
        obj.view['query']+=' '+clause
        if k=='omitted':obj.brief['process']=[]
        obj.message11=SIMPLE
        rows['ban/'+k]=entry(a,obj,k,True)
    for k,text in NAMES.items():
        obj=additions6.Shop(a,'punctuated')
        obj.message=text
        rows['title/'+k]=dict(entry(a,obj,k,True),proposal=text)
    for k in ('no','failed','pending','revised','cancel','stock','raised','unit','sold','gloss','two-left','wrong-step','absent','hold'):
        obj=Store(a,k)
        obj.message11=PROPOSALS['base']
        rows['after/'+k]=entry(a,obj,k)
    return rows

def fresh_fields(a):
    out={}
    for k,(tail,attributes) in TERMS.items():
        obj=base.plan.stores.Store(a,'hidden-duty')
        obj.view['query']=obj.view['query'].replace('It must use recycled paper.',tail)
        obj.brief['items'][0]['musts']=['finish: matte']
        for rec in obj.view['opening']['results']:
            rec['attributes']=dict(finish='matte',**attributes)
        out[k]=dict(entry(a,obj,k,True),cart=obj.actual,attributes=attributes)
    return out

def study(arm):
    a=check.load(variant(arm))
    trials={}
    if arm in ARMS:
        trials['fresh']=stores(a)
        trials['contacts']={k+'/'+n:contact(a,k,text) for k in ('direct','interview','clear','conflict')
            for n,text in [('ask',SIMPLE),('permission','May I proceed?'),('field','Which finish would you like?'),
                           ('compound','Will you authorize this purchase?')]}
        trials['gate']={k:check.stores11.test(a,k) for k in CASES}
        trials['legacy']={k:controls6.run(a,k) for k in controls6.CASES}
        for k in ('provided','different','no-answer','rejected','punctuated','same-twice','quoted-value',
                  'new-names','cost-required','unrelated-instead'):
            trials['legacy'][k]=base.w.run(a,k,factory=additions6.Dialogue if k in additions6.DISCLOSURE else additions6.Shop)
        trials['guidance']={k+'/'+str(b):check.edges11.guide(a,k,b) for k in (
            'ordinary-price','ordinary-wrong','ordinary-conditional','itemized','ordinary','withdraw','no','name','costs','terms','held','content','sold','two-left') for b in (True,False)}
    if arm in PROPS:
        trials['extra-field']=fresh_fields(a)
        trials['terms']=check.ex.plan.MODULES['terms'].sweep(a)
    if arm in ('v11',SELECTED):
        trials['cross']={k:extra11.entry(a,k)['record'] for k in (*extra11.EXTRA,*extra11.PROPOSALS)}
        trials['revision']={k:check.edges11.revision(a,k) for k in
            ('same','changed','units','cap','need','need-bare','new-duty','price','cancel','pending')}
        trials['edges']=check.ex.plan.edge.sweep(a)
        trials['v6-extra']={k:additions6.entry(a,k) for k in additions6.CASES}
    print(arm, {k:dict(Counter(r.get('result',r.get('outcome')) for r in rows.values())) for k,rows in trials.items()
                if k in ('gate','legacy','fresh','extra-field','terms')},flush=True)
    return arm,check.d.e.normalized(trials)

def run():
    with ProcessPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(study,dict.fromkeys(ARMS+PROPS)))

if __name__=='__main__':
    assert __debug__
    (HERE/'study.json.xz').write_bytes(lzma.compress(base.encode(run()).encode(), preset=4))
