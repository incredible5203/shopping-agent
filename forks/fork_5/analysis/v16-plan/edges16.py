"""Independent ambiguity, consent, seller and ownership controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study16 import *

def answers(a):
    rows={}
    for tag in ('no','avoid','word','comma','literal','before','after','multi','second','zero','missing','string','points',
                'other-field','other-question','free','drop','crowded','extra','unseen','preference','digits','space','twice','unknown'):
        value={'digits':'XL2','preference':'preference','space':'dark green'}.get(tag,'green')
        raw={'word':'Green.','comma':'No, green.','avoid':'Avoid green!', 'before':'Please no green.',
             'after':'No green or blue.','twice':'No green. No green.'}.get(tag,'No '+value+'.')
        first=probes15.product('NB-52','blue' if tag=='unseen' else value)
        if tag=='unknown':first['attributes']['finish']=None
        products=[first]
        if tag=='literal':products.append(probes15.product('NB-77','No green'))
        q=probes15.setup(a,products)
        if tag=='multi':q.items.append(a.Item('holder','Holders',1,[]))
        item={'second':2,'zero':0,'string':'1'}.get(tag,1)
        need=('material' if tag=='other-field' else 'finish')+': '+value
        entry=dict(item=item,need=need)
        if tag=='points':entry.update(points=True)
        if tag=='missing':del entry['item']
        heard=dict(needs=[entry])
        if tag in ('drop','free','crowded'):heard[tag]=[1]
        if tag=='extra':heard['needs'].append(dict(item=1,need='weight: standard'))
        ask='Which size?' if tag=='other-question' else 'Which finish?'
        sent=[(1,ask,raw)]
        got=q.keep_negation(sent,deepcopy(heard))['needs'][0]['need']
        rows[tag]=dict(need=need,got=got,response=raw,question=ask,changed=need!=got)
        assert not q.step and not q.msg_used
    return rows

def ownership(a):
    out={}
    for tag in ('valid','long','pair','split','second-key','wrong-name','owner-empty','bad-owner',
                'alias','multi','no-term','no-quote','repeat','stale','dropped','same-name','absent'):
        products=[probes15.product('NB-52','oak'),probes15.product('NB-77','pine')]
        for r in products:
            r['brand']='Decorative writing goods' if tag!='valid' else 'X'
            if tag=='alias':r['product_category']=r.pop('category')
            if tag=='absent':r.pop('category')
        if tag=='pair':products[1]['category']='Covers'
        if tag=='split':products[1]['shelf']=products[1].pop('category')
        if tag=='second-key':products[1]['department']='Covers'
        if tag=='owner-empty':products[1]['category']=' '
        if tag=='bad-owner':products[1]['category']=None
        if tag=='same-name':products[1]['brand']='Notebooks'
        if tag=='wrong-name':
            for r in products:r['category']='Covers'
        q=probes15.setup(a,products)
        if tag=='multi':q.items.append(a.Item('cover','Covers',1,[]))
        if tag=='no-quote':q.request='Bring me one notebook.'
        if tag=='repeat':q.request+=' Also check category "Covers".'
        before=q.category_key()
        if tag!='no-term':q.items[0].told=['finish: oak']
        if tag=='dropped':q.items[0].dropped=['finish: oak']
        key=q.category_key()
        ids=q.named_ids(1)
        if tag=='stale':q.absorb({'results':[dict(products[0],category='Covers'),dict(products[1],category='Covers')]})
        out[tag]=dict(before=before,key=key,ids=ids,after=q.category_key(),final=q.named_ids(1),active=q.needs_now(),
                      query=q.request,owner=q.items[0].shelf)
    return out

def consent(a):
    q=probes15.setup(a)
    results={}
    for label,text in [('plain','Do you approve this order?'),('currency','Please approve this cart for 6 GBP?'),
                       ('unit','Please approve this cart for 6 US cents?'),('total','Please approve this cart for a total of 6 GBP?'),
                       ('both','Please approve this cart for a total of 6 US cents?'),
                       ('wrong-amount','Please approve this cart for 700 GBP?'),('condition','May I proceed if cheaper?')]:
        results[label]=dict(question=text,recognized=q.consent_question(text))
    return results

def run(arms):
    results={}
    for arm in arms:
        a=ex.load(variant(arm))
        results[arm]=dict(hearing=answers(a),ownership=ownership(a),consent=consent(a),
                          seller={key:contacts15.seller(a,key) for key in ('later-only','initial')},
                          ordinary=episode(a,'plain'),amount=episode(a,'plain',readback='amount'),
                          no_read=episode(a,'plain',readback=False),brand=episode(a,'plain',brand='Sample'))
    return normalize(results)
if __name__=='__main__':
    assert __debug__
    pin()
    write('edges.json.xz',run(sys.argv[1:]))
