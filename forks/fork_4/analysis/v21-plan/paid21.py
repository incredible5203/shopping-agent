"""Reconstruct the recorded environment. Judge labels only enter offline attribution."""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
from decimal import Decimal
import sys, json, lzma, re

HERE=Path(__file__).resolve().parent
SIM=HERE.parents[3]/'notes/race52-57-simulation-Codex'
PINS={'evidence.json.xz':'b3c9103b5ac73bf1d9e7c6e6b6d31d9576a525d2d80b26512451080f506cf461',
      'cases.jsonl.xz':'82eb731cea3c1adeec18930407ceb5affc9163088430095f1a896e256bf21629',
      'shop.py':'e31ee833948869032e5a317babf576d73cd3af84fba4846c4290c88495999e8a',
      'build.py':'7525abfc3e83c44167cb259f01b778554fa059d364cf0e6e8606834f7842a178'}
assert all(sha256((SIM/name).read_bytes()).hexdigest()==v for name,v in PINS.items())
sys.path.insert(0,str(SIM))
import shop as s

def panel():
    cs={r['task']:r for r in s.cases()}
    records=defaultdict(dict)
    for base in json.loads(lzma.decompress((SIM/'evidence.json.xz').read_bytes())).values():
        path,pin=base['plan']['pins']['f4v20']
        assert pin==sha256((SIM.parents[1]/path).read_bytes()).hexdigest()=='f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7'
        for record in base['records']:
            r=record['result']
            assert r['label'] not in records[r['task']]
            records[r['task']][r['label']]=record
    assert len(cs)==len(records)==540
    for task,c in sorted(cs.items()):
        group=records[task]
        rec=group['f4v20']
        c['wording']=rec['result'].get('wording','observed')
        yield c,rec['result'],rec['actions'],[k for k,e in group.items() if k!='f4v20' and e['result']['passed']]

def replay(c,a):
    shop=s.Shop(c)
    for i,act in enumerate(a,1):
        o=shop.respond(dict(step=i,action=act))['observation']
        yield i,act,o,shop

def inspect(c,r,a,peers):
    lines=c['lines']
    targets=[[p for p in c['products'] if s.matches(p,l)] for l in lines]
    best=[{p['id'] for p in group if p['price']==min(t['price'] for t in group)} for group in targets]
    seen,full,added={},{},{}
    asked=first=lost=0
    contacts=[]
    errors=[]
    for i,t,o,shop in replay(c,a):
        name=t['name']
        if 'error' in o or 'issue' in o:errors.append(i)
        if name in ('find_goods','detail_product','contrast_products'):
            for row in o.get('listings_set',[o]):
                if 'id' in row:
                    seen.setdefault(row['id'],i)
                    if 'facts' in row:full.setdefault(row['id'],i)
        if name=='contact_customer':
            if shop.asked and not asked:
                asked=i
                field=lines[c['hidden']]['criterion']['field']
                contacts.append('field' if s.tokens(field)<=s.tokens(t['args']['note_text']) else 'generic')
            elif shop.consent:contacts.append('yes')
            elif o.get('value','').startswith('I have no other'):contacts.append('neutral')
            else:contacts.append('wait')
        if name=='put_quantity' and 'qty' in o:
            k=o['id']
            if o['qty']>0:
                added.setdefault(k,i)
                if not first:first=i
            else:added.pop(k,None)
            if 'yes' in contacts and not shop.consent:lost+=1
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart) and shop.messages==r['messages']
    assert bool(asked)==r['asked'] and shop.consent==r['approval'] and len(a)==r['steps']
    defects=[]
    proof=[]
    seen_opt=[]
    for j,(line,opts) in enumerate(zip(lines,best)):
        fact=line['criterion']
        key=fact and fact['field']
        evidence=seen if not fact or key=='brand' else full
        def earliest(pool):
            return min((pool[o] for o in opts if o in pool),default=0)
        proof.append(earliest(evidence))
        seen_opt.append(earliest(seen))
        ids=[k for k in shop.cart if shop.by_id[k]['aisle_name']==line['category']]
        if not ids:continue
        assert len(ids)==1
        k=ids[0]
        row=shop.by_id[k]
        assert shop.cart[k]==line['qty'] and row['stock_ok']
        if s.matches(row,line):continue
        value=row['brand'] if key=='brand' else row['facts'].get(key)
        defects.append(dict(line=j,add=added[k],detail=evidence.get(k,0),origin='reply' if j==c['hidden'] else 'explicit',
                            problem='absent' if value is None else 'conflict',cheaper=row['price']<min(p['price'] for p in targets[j])))
    if shop.cart:
        assert len(shop.cart)==len(lines) and all(any(p['category']==shop.by_id[k]['aisle_name'] for p in lines) for k in shop.cart)
    ready=s.evaluate(c,'order',shop.cart,True,True,False) if shop.cart else 'empty'
    cut=first or len(a)
    def coverage(step):
        if not all(i and i<step for i in seen_opt):return 'unseen'
        if not all(i and i<step for i in proof):return 'unopened'
        if c['hidden'] is not None and not 0<asked<step:return 'unanswered'
        return 'exposed'
    return dict(mode=c['mode'],race=c['race'],wording=c.get('wording'),verdict=r['verdict'],size=len(lines),
                first=first,reply=asked,contacts=contacts,approval=c['approval'],consent=shop.consent,edits_after_yes=lost,
                proof=proof,listed=seen_opt,at_first=coverage(cut),at_exit=coverage(len(a)),cart=ready,defects=defects,
                errors=errors,steps=len(a),calls=r['calls'],usd=round(r['charged'],9),peers=peers)

def summarize(rows):
    return dict(n=len(rows),calls=sum(r['calls'] for r in rows),usd=str(sum(Decimal(str(r['usd'])) for r in rows)),
                details={k:Counter(str(r[k]) for r in rows) for k in ('cart','mode','at_first','at_exit','wording','consent','size')},
                messages=Counter(len(r['contacts']) for r in rows),contact_paths=Counter(' '.join(r['contacts']) for r in rows),
                errors=sum(bool(r['errors']) for r in rows),full_steps=sum(r['steps']==55 for r in rows),
                edited_before_answer=sum(bool(r['first'] and r['first']<r['reply']) for r in rows),
                paired=Counter(','.join(sorted(r['peers'])) or 'neither' for r in rows),
                defects=Counter((d['origin']+' '+d['problem']+' '+('prior' if 0<d['detail']<d['add'] else 'late' if d['detail'] else 'unknown')) for r in rows for d in r['defects']),
                cheaper=sum(d['cheaper'] for r in rows for d in r['defects']))

def run():
    data={c['task']:inspect(c,r,a,peers) for c,r,a,peers in panel()}
    groups=defaultdict(list)
    for r in data.values():
        groups[r['verdict']].append(r)
        if r['verdict']=='false_decline':groups['declined_'+r['cart']].append(r)
    return dict(inputs=PINS,summary={k:summarize(v) for k,v in groups.items()},tasks=data)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,ensure_ascii=False))
