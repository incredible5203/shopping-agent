"""New checkout and product combinations, using the isolated transport with agent_main."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'v12-plan'))
import study12 as lab
from control12 import base, check, CONTROL
from panels12 import SELECTED
from trial12 import variant
from unittest.mock import patch

FIELDS = {
    'material-cap': ('It must use hemp cord. You may send at most 1 message.', {'material description':'hemp cord'}),
    'material-plain': ('It must use hemp cord.', {'material description':'hemp cord'}),
    'material-unrelated': ('It must use hemp cord. Send at most 1 message.', {'material description':'hemp cord','not suitable for':'hemp cord'}),
    'material-contradiction': ('Use only hemp cord. Send at most 1 message.', {'material description':'hemp cord','cord':'nylon'}),
    'material-exact': ('Category "notebooks" with "cord" exactly "hemp". I require hemp cord.', {'material description':'hemp cord'}),
    'material-wrong': ('I require hemp cord.', {'material description':'hemp cord replacement'}),
    'two-polite': ('Nylon cord, please. Hemp cord, please.', {'cord':'hemp'}),
    'same-polite': ('Hemp cord, please. Hemp cord, please.', {'cord':'hemp'}),
    'short-then-must': ('Nylon cord, please. It must use hemp cord.', {'cord':'hemp'}),
    'suffix-absent': ('I require hemp cord. You may send at most 2 messages.', {'colour':'orange'}),
    'suffix-proven': ('I require hemp cord. You may send at most 2 messages.', {'cord':'hemp'}),
    'suffix-waived': ('It must use hemp cord. Actually any cord is fine. Send at most 1 message.', {'cord':'nylon'}),
    'polite-wrong': ('Hemp cord, please. Send at most 1 message.', {'cord':'nylon'}),
    'two-keys': ('Hemp cord, please.', {'cord':'hemp','Cord':'nylon'}),
}
PROPOSALS = {
    'title-digit':'Do you approve the order for 1 Pendant lamp costing 12 EUR?',
    'title-word':'Do you approve the order for one Pendant lamp costing 12 EUR?',
    'title-two':'Do you approve the order for 2 Pendant lamp costing 12 EUR?',
    'title-fx':'Do you approve the order for 1 Pendant lamp costing 12 CHF?',
    'title-extra':'Do you approve the order for one Pendant lamp costing 12 EUR including membership?',
    'title-wrong':'Do you approve the order for 1 small lamp costing 12 EUR?',
    'title-only':'Would you approve the order for 1 Pendant lamp?',
    'price-first':'The basket totals 16.000 GBP. May I submit this order now?',
    'extra-tail':'The basket totals 16 GBP. May I submit this order now? Add a renewal.',
    'price-change':'The basket totals 16.01 GBP. May I submit this order now?',
    'price-wrong':'Would you approve this purchase at 17 GBP? Reply yes to proceed.',
    'one-more':'Can you approve this purchase and issue a gift card?',
}
BAN = {
    'omit':'Do you approve?',
    'normal':'Do you approve this order?',
    'authorise':'Can you authorise this cart?',
    'named':'Do you approve this notebook at 16 GBP?',
    'neutral':'What type of binding do you need?',
    'address':'Can you confirm the delivery address?',
    'offer':'Which of these prices works for you?',
}
def run(code):
    a=check.load(code)
    with patch.object(lab,'TERMS', FIELDS):
        rows=lab.fresh_fields(a)
    for k,text in PROPOSALS.items():
        if k.startswith('title-'):
            obj=lab.additions6.Shop(a,'punctuated')
            obj.message=text
        else:
            obj=lab.Store(a,'ordinary')
            obj.message11=text
        rows[k]=dict(lab.entry(a,obj,k,True),proposal=text)
    for k,question in BAN.items():
        rows['ban-'+k]=lab.contact(a,'direct',question)
    return check.d.e.normalized(rows)

def trace(code):
    from collections import Counter
    import json
    a=check.load(code)
    changed=set(json.loads((Path(__file__).parent.parent/'v12-plan/inventory.json').read_bytes())['changed'])
    visits=Counter()
    def profile(frame,event,arg):
        fn=frame.f_code
        if event=='call' and fn.co_filename=='<plan>' and fn.co_qualname in changed:
            visits[fn.co_qualname]+=1
    obj=lab.Store(a,'ordinary')
    obj.message11=PROPOSALS['price-first']
    old=sys.getprofile()
    try:
        sys.setprofile(profile)
        row=lab.entry(a,obj,'price-first')
    finally:
        sys.setprofile(old)
    assert row['terminal']==['pay'] and set(visits)==changed,visits
    return dict(visits=visits,history=check.d.e.normalized(row))

def mixed_offer(code):
    # Reproduce the rejected global block next to the listing-specific decision.
    marker='                ambiguous = len(keys) > 1'
    assert code.count(marker)==1
    global_block=code.replace(marker,marker+'\n'+
        '                if ambiguous:\n                    self.field_terms[(owner, key)] = False')
    rows={}
    for label,source in (('v11',CONTROL.decode()),('global',global_block),('v12',code)):
        a=check.load(source)
        obj=lab.base.plan.stores.Store(a,'hidden-duty')
        obj.view['query']=obj.view['query'].replace('It must use recycled paper.','Hemp cord, please.')
        obj.brief['items'][0]['musts']=['finish: matte']
        first,second=obj.view['opening']['results']
        first['attributes']=dict(finish='matte',cord='hemp',Cord='nylon')
        second['attributes']=dict(finish='matte',cord='hemp')
        row=lab.entry(a,obj,'mixed-case',True)
        rows[label]=dict(row,cart=obj.actual)
        if label=='global':
            assert row['terminal']==['leave'] and not row['contacts']
        else:
            assert row['terminal']==['pay'] and obj.actual=={second['sku']:2}
            assert len(row['contacts'])==1 and row['paid']+row['unknown']<=48855
    return check.d.e.normalized(rows)

def evidence(code):
    original=run(CONTROL.decode())
    trial=run(variant(SELECTED))
    actual=run(code)
    valid=set('material-cap material-plain same-polite suffix-proven suffix-waived title-digit title-word title-only price-first'.split())
    assert len(actual)==33
    for key,r in actual.items():
        if key.startswith('ban-'):
            count=int(key in ('ban-neutral','ban-address','ban-offer'))
            # Direct act dispatches the tool. Its caller owns the message counter.
            assert len(r['contacts'])==r['steps']==count and r['used']==0
            assert not r['proof'] and (count or r['hold']=='approval contact prohibited')
            continue
        assert r['end'] and r['terminal']==[r['outcome']]==(['pay'] if key in valid else ['leave']),key
        assert len(r['contacts'])==int(key in valid) and r['paid']+r['unknown']<=48855
    def changes(data):
        return sorted(k for k,r in actual.items() if
            (r.get('outcome'),len(r['contacts']))!=(data[k].get('outcome'),len(data[k]['contacts'])))
    assert set(changes(trial))=={'material-cap','title-only','title-digit','two-polite',
                                 'short-then-must','two-keys','ban-omit'}
    return dict(sha256=base.sha(code.encode()),reference=base.sha(CONTROL),trace=trace(code),
                mixed=mixed_offer(code),changed_from_control=changes(original),changed_from_trial=changes(trial),
                cases={k:dict(v11=original[k],trial=trial[k],v12=v) for k,v in actual.items()})
