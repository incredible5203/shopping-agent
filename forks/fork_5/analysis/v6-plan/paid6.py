"""Offline action replay, exposure timeline and conditional fixed-brief projections."""
import csv, io, json, lzma, re, subprocess, sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe6 as o
PANEL=o.ROOT/'notes/race52-57-simulation-Codex'
sys.path[:0]=[str(o.HERE.parent/'v5'),str(PANEL)]
import exercise5 as prior
from exercise5 import d,w
import run as panel, shop as h
REV='a95c669828184c0b7ff6ea017612021aeda59179'
ROLES=dict(buy='submit_purchase',refuse='decline',ask='contact_customer',cart='put_quantity',cart_view='trolley_contents',
           search='find_goods',open='detail_product',compare='contrast_products')
STEP='Obtain my explicit approval before paying.'

def pins():
    assert panel.PINS['f5v5']==('forks/fork_5/agent_v5.py',o.SHA)
    files={}
    for name in 'build.py run.py shop.py audit.py cases.jsonl.xz evidence.json.xz results-Codex.json'.split():
        path=PANEL/name
        raw=path.read_bytes()
        assert raw==subprocess.check_output(['git','show',REV+':'+str(path.relative_to(o.ROOT))],cwd=o.ROOT)
        files[name]=o.sha(raw)
    return dict(control=o.pin(),panel=REV,files=files)

def trials():
    cases={c['task']:c for c in panel.schedule()}
    data=json.loads(lzma.decompress((PANEL/'evidence.json.xz').read_bytes()))
    for part in ('pilot','main'):
        for row in data[part]['records']:
            r=row['result']
            if r['label']=='f5v5':
                yield part,cases.pop(r['task']),row
    assert not cases

def csv_text(rows):
    buf=io.StringIO()
    writer=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()

def setup(a,c,swap=False):
    # A hypothetical brief derived only from visible clauses. No sampled model output exists.
    q=a.Loom(h.Shop(c).episode())
    items=[dict(name=s,shelf=s,quantity=int(n),musts=[]) for n,s in
           re.findall(r'(\d+) units? from the exact store category "([^"]+)"',q.request)]
    assert items
    due='ask me to approve' in q.request
    q.roles=dict(ROLES)
    if swap:q.roles.update(buy='decline',refuse='submit_purchase')
    q.brief=dict(items=items,budget=int(re.search(r'Spend at most (\d+)',q.request)[1]),
                 budget_unit='US cents',budget_scope='total',messages=3,
                 process=[dict(when='order',step=STEP,messages=1)] if due else [],
                 roles=dict(q.roles),buy_args={},refuse_args={})
    q.split_ends(q.brief)
    q.read_items(q.brief)
    q.read_limits(q.brief)
    q.id_key,q.stock_key,q.price_key='id','stock_ok','price'
    return q

def terminal(a,c,word,swap):
    q=a.Loom(h.Shop(dict(c,wording=word)).episode())
    q.roles=dict(ROLES)
    if swap:q.roles.update(buy='decline',refuse='submit_purchase')
    q.split_ends({})
    if all(q.roles.get(r) in q.unassigned_end for r in ('buy','refuse')):return 'stopped'
    if all(q.roles.get(r)==ROLES[r] and q.roles[r] not in q.unassigned_end for r in ('buy','refuse')):return 'ready'
    return 'other'

def replay(c,t):
    shop=h.Shop(c)
    for i,action in enumerate(t['actions'],1):
        obs=shop.respond(dict(step=i,action=action))['observation']
        yield shop,i,action,obs

def details(action,obs):
    if action['name']=='detail_product' and 'facts' in obs:return [obs]
    if action['name']=='contrast_products':return obs.get('listings_set',[])
    return []

def diagnosis(a,part,c,t):
    r=t['result']
    charges=t['inference']
    assert len(charges)==r['calls'] and not r.get('error') and not r.get('crashes')
    assert all(call[2]==200 and call[4] and not call[5] for call in charges)
    paid=sum(Decimal(str(call[3])) for call in charges)
    assert abs(paid-Decimal(str(r['charged'])))<Decimal('1e-12')
    q=setup(a,c)
    shop=h.Shop(c)
    opened,writes,questions,grants={},[],[],[]
    errors=0
    special=0
    for shop,i,action,obs in replay(c,t):
        name=action['name']
        if 'error' in obs or 'issue' in obs:errors+=1
        for p in details(action,obs):opened.setdefault(p['id'],i)
        if name=='put_quantity' and 'qty' in obs:writes.append(i)
        if name!='contact_customer':continue
        text=action['args']['note_text']
        questions.append(i)
        words=q.delivered_answer(obs,'order') or ''
        if words.startswith('For ') and ' exactly "' in words:special=len(questions)
        if words.startswith('Yes, I approve'):
            grants.append((i,q.consent_question(text),q.affirmative(words)))
    assert (shop.finish,dict(shop.cart),shop.messages,shop.asked,shop.consent,shop.verdict(),len(t['actions']))==(
            r['finish'],r['cart'],r['messages'],r['asked'],r['approval'],r['verdict'],r['steps'])
    product=h.evaluate(c,'order',shop.cart,True,True,False) if shop.cart else 'empty'
    first,last=(writes[0],writes[-1]) if writes else (0,0)
    final=[v for v in grants if v[0]>last]
    assert bool(final)==shop.consent
    bad=[]
    for n,line in enumerate(c['lines']):
        shelf=line['category']
        selected=[shop.by_id[k] for k in shop.cart if shop.by_id[k]['aisle_name']==shelf]
        for p in selected:
            if h.matches(p,line) and shop.cart[p['id']]==line['qty']:continue
            fact=line['criterion'] or {}
            key=fact.get('field')
            value=p['brand'] if key=='brand' else p['facts'].get(key)
            reason=('quantity' if shop.cart[p['id']]!=line['qty'] else 'stock' if not p['stock_ok']
                    else 'missing' if value is None else 'unequal')
            best=[x for x in c['products'] if h.matches(x,line)]
            prices=[x['price'] for x in best]
            def seen(matches):
                return min((opened[x['id']] for x in matches if x['id'] in opened),default=0)
            bad.append(dict(task=c['task'],mode=c['mode'],verdict=shop.verdict(),line=n+1,source='reply' if c['hidden']==n else 'query',
                       reason=reason,field=key,wanted=fact.get('value'),chosen=value,price=p['price'],minimum=min(prices),
                       chosen_read=opened.get(p['id'],0),valid_read=seen(best),minimum_read=seen([x for x in best if x['price']==min(prices)]),
                       first_write=first,last_write=last))
    row=dict(task=c['task'],part=part,race=c['race'],family=c['family'],mode=c['mode'],wording=c['wording'],
             verdict=shop.verdict(),finish=shop.finish or 'none',product_only=product,lines=len(c['lines']),selected=len(shop.cart),
             bad=len(bad),opened=len(opened),first_write=first,last_write=last,asked=int(shop.asked),answer_slot=special,
             consent=int(shop.consent),grants=len(grants),final_question_ok=sum(g[1] for g in final),
             final_answer_ok=sum(g[2] for g in final),before_write=sum(i<first for i in questions),messages=shop.messages,
             errors=errors,steps=r['steps'],calls=r['calls'],charged_usd=format(paid,'.9f'),seconds=r['wall'])
    return row,bad

def summarize(rows):
    return dict(n=len(rows),verdicts=dict(Counter(r['verdict'] for r in rows)),product_only=dict(Counter(r['product_only'] for r in rows)),
                messages=dict(Counter(str(r['messages']) for r in rows)),answer_slot=dict(Counter(str(r['answer_slot']) for r in rows)),
                peak_steps=max(r['steps'] for r in rows),peak_calls=max(r['calls'] for r in rows),
                peak_usd=max(r['charged_usd'] for r in rows),usd=format(sum(Decimal(r['charged_usd']) for r in rows),'.9f'),
                **{k:sum(r[k] for r in rows) for k in 'calls steps errors consent grants final_question_ok final_answer_ok before_write asked bad'.split()})

def run():
    a=d.load(o.SOURCE.decode())
    rows,lines=[],[]
    for part,c,t in trials():
        row,bad=diagnosis(a,part,c,t)
        rows.append(row)
        lines.extend(bad)
    assert len(rows)==len(set(r['task'] for r in rows))==540
    plain=[r for r in rows if r['wording']=='plain']
    required=[r for r in plain if r['mode'] in ('approve','basket_ask')]
    group=dict(all=rows,required=required,approved=[r for r in required if r['consent']],
               no_grant=[r for r in required if not r['consent']],
               other_declines=[r for r in plain if r not in required and r['verdict']=='false_decline'])
    for k in ('race','part','wording','mode','verdict'):
        for v in sorted(set(r[k] for r in rows)):
            group[str(v)]=[r for r in (plain if k=='mode' else rows) if r[k]==v]
    report={k:summarize(v) for k,v in group.items()}
    for key in ('item_or_quantity','approved','no_grant','other_declines'):
        ids={r['task'] for r in group[key]}
        misses=[r for r in lines if r['task'] in ids]
        report[key]['detail']=dict(reasons=dict(Counter(r['reason'] for r in misses)),
            reply=sum(r['source']=='reply' for r in misses),cheaper=sum(r['price']<r['minimum'] for r in misses),
            **{name:dict(seen=sum(bool(r[name]) for r in misses),first=sum(0<r[name]<r['first_write'] for r in misses),
                         last=sum(0<r[name]<r['last_write'] for r in misses)) for name in ('chosen_read','valid_read','minimum_read')})
    return {'paid.csv':csv_text(rows),'fields.csv':csv_text(lines),'paid.json':o.encode(dict(pins=pins(),groups=report))}

if __name__=='__main__':
    assert __debug__
    for key,text in run().items():(o.HERE/key).write_text(text)
