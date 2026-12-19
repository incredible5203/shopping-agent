# Reproducing the fork_4 v35 investigation

Run inside private/oro at this study's commit with Bash and the same Python environment as the v34 build. Use **only the first two blocks together** to check the stored artifacts, including every JSON digest and both frozen paths. Full regeneration uses the first block and blocks three onward in order in a disposable checkout. Run block two again after regeneration. Keep the local historical inputs, peer set and repository history available. Times and the number of comparable peers can vary.

The v26 simulation code runs only on its own local cases. No practice-world implementation, downloaded miner, live model, real order or network call is involved. Heron is loaded from the pinned local agent with the inherited simulator loader. The contact and order names in traces are simulated transmissions. No transcript is continued after a changed model request. The controlled callbacks intentionally supply new replies under their own stated rules.

## Definitions and source pins


```bash
set -euo pipefail
plan=forks/fork_4/analysis/v35-plan
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='129582cfee31a995cf80a8627328b6910d89cec3'
v.PIN='a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143'
v.LAB=Path('/tmp/oro-f4-v1/v35-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v35-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v34.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v34.py'))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    return s
v.variant=variant
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()

import study29 as s
def prior32(name):return out(name,'v32-build')
def saved(key):return out(key,'v33-plan')
def keep(key,data):(work/'out'/(key+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def source32(key):
    if key.startswith('build-'):return prior32('fresh-'+key[6:])['source']['digest']
    return result('verified')['records'][key]['selected']

def physical33(name):return out(name,'v33-build')
def report(key):return out(key,'v34-plan')
def write_json(key,data):keep(key,data)
@cache
def currentref():return saved('verified')
def previous_digest(key):
    if key.startswith(('planned-','novel-')):
        return physical33(key.replace('novel-','fresh-',1))['source']['digest']
    return currentref()['records'][key]['selected']
from collections import defaultdict
import lzma,copy,csv,itertools,subprocess
from types import SimpleNamespace
def physical34(k):return out(k,'v34-build')
def given(k):return out(k,'v35-plan')
def past(k):return out(k,'v34-race58')
def norm35(x):return json.loads(json.dumps(x,default=sorted))
def load35(arm):
    import dispatch27 as d
    return d.h.load(v.write(arm))
race=Path('winners/research/race58-2026-12-19')
sim=Path('notes/race52-57-simulation-Codex')
sys.path.insert(0,str(p.parent/'v27-plan'))
COMMON
)
run35() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Read-only evidence and decision checks

```bash
run35 <<'VERIFY'
def verify():
    pin=profile('D')
    assert pin==dict(bytes=898908,usable=1091,sha256='b882e0be9e9d2f0139a8c2d9994369aa422e4c84609b4cc37677dc440c5b6db6')
    assert base() and profile('base')==report('verified')['candidate']
    for f in ('agent_v34.json','dist/gate-v34.json'):
        assert v.c.git(v.BASE,f)==(v.c.FORK/f).read_bytes()
    import ast
    assert ast.dump(ast.parse(variant('J')))==ast.dump(ast.parse(variant('D')))
    gate=given('scan')
    assert gate['ok'] and gate['artifact_sha256']==pin['sha256'] and gate['artifact_bytes']==gate['source_bytes']==pin['bytes']
    assert gate['similarity_ok'] and gate['size_ok'] and not any(gate[x] for x in ('security_faults','identity_findings','explanatory_text','team_identity'))
    assert given('excluded')['artifact_sha256']==profile('J')['sha256'] and not given('excluded')['ok']
    retained=given('retained');old=report('verified')
    assert len(retained)==146 and sum(x['n'] for x in retained.values())==18328
    for k,r in retained.items():
        assert r['sha256']==pin['sha256'] and r['digest']==r['expected']
        if k.startswith('probe-'):expected=physical34('fresh-'+k[6:])['source']['digest']
        elif k in old['independent']:expected=report(k)['QI']['digest']
        else:expected=old['records'][k]['selected']
        assert expected==r['digest'],k
    assert len(given('legacy'))==34 and all(x['sha256']==pin['sha256'] for x in given('legacy').values())
    assert given('race')['pin']==pin and sum(r['n'] for r in given('race')['groups'].values())==855
    idx=given('audit-index')
    assert idx['after']['sha256']==pin['sha256'] and idx['changed']==['CartLines.basket_ok'] and not idx['introduced_state']
    for key in ('audit-accepted','audit-coverage','audit-carts','check-history','check-trace','check-limits','audit-timing'):assert given(key)['sha256']==pin['sha256'],key
    assert given('audit-paths')['trial']==pin['sha256']
    assert not given('check-limits')['result']['needs_review'] and not given('audit-timing')['needs_review']
    assert given('audit-timing')['digests']['v34']==given('audit-timing')['digests']['D']
    assert given('check-trace')['result']['equivalent'] and given('check-history')['summary']['credited_exact']==44
    assert not given('check-history')['summary']['changed']
    for name,key in [('audit-coverage','stats'),('audit-accepted','summary')]:
        dd=given(name)[key]
        assert sum(x['n'] for x in dd.values())==540 and not any(x['changed'] or x['lost'] for x in dd.values())
    cost=given('audit-cost')
    assert cost['D']['rows']==cost['base']['rows'] and len(cost['D']['rows'])==36
    h=given('historical')
    assert set(h)==set(given('timeline')['tasks'])==set(given('changes')['tasks'])==set(given('windows')['records'])
    assert len(h)==540 and sum(x['passed'] for x in h.values())==371
    assert len(given('breakdown')['family'])==18 and len(past('episodes'))==180
    assert len(given('allocation'))==10016
    counts={}
    for arm in 'base A F AF T S D'.split():
        rows=given('allocation')
        counts[arm]=dict(allowed_bad=sum(not good and arm in allowed for *_,good,allowed in rows.values()),
            denied_good=sum(good and arm not in allowed for *_,good,allowed in rows.values()),
            lost=sum(good and 'base' in allowed and arm not in allowed for *_,good,allowed in rows.values()))
    assert counts['D']==dict(allowed_bad=0,denied_good=682,lost=0)
    assert counts['base']['allowed_bad']==2371 and counts['S']['allowed_bad']==125
    for name in ('flow','finish'):
        trial=given(name)
        for arm,result in trial['arms'].items():
            assert profile(arm)==result['pin']
            all_rows=trial['baseline']|result['changes']
            assert len(all_rows)==972 and digest(all_rows)==result['digest']
        d=trial['arms']['D']['totals']
        assert d['blocked']==57 and d['class_consistent']==133 and d['lost_end']==(2 if name=='finish' else 57)
        assert not any(d[k] for k in ('new','loss','extra_steps','extra_msgs','extra_requests'))
        assert trial['arms']['A']['totals']['new_risk']==8
    for target in ('alternate','ending','schema'):
        r=given(target)
        assert pin in (r['pins'] if isinstance(r['pins'],list) else r['pins'].values())
    schedules=given('schedules')['schedules'];reference=given('alternate')['rows']
    assert set(schedules)=={'isolated','interleaved','shuffled'}
    for design in schedules.values():
        assert sorted(design['sequence'])==sorted(reference)
        for label in ('base','D'):
            assert design['rows'][label]==[digest(reference[k]['base'] if label=='base' else (reference[k]['delta'] or reference[k]['base'])) for k in design['sequence']]
    assert given('alternate')['stats']['missed_change']==42 and given('alternate')['stats']['prevented']==8
    assert len(given('identity')['C']['lost'])==5 and len(given('identity')['C']['prevented'])==5
    assert given('identity')['D']['digest']==given('identity')['base']['digest']
    assert given('search')['stats']['local']['loss']==6
    return dict(control=profile('base'),commit=v.BASE,candidate=pin,arm='D',freeze=False,installed=False,submitted=False,paid=False,
        release=False,completion_hold=True,arms={arm:profile(arm) for arm in 'base J A F AF N T S C D DC W G WG DW DG DWG'.split()},
        previous_flags=old['residual'],allocation=counts,peers=gate['compared'],files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [work/'trials.json',*sorted((work/'out').glob('*.json'))] if f.stem!='verified'})
found=verify()
assert found==given('verified')
print('verified',found['candidate'],len(found['files']),found['peers'])
VERIFY
```

## Historical exposure, first availability and later changes

The grader is read only after selection or for the retrospective labels. Candidate windows disable model reranking. The profile only sees observations for its own time and category. The last, full-catalog label is an offline consistency reference.

```bash
run35 <<'HISTORY'
import dispatch27 as d
from build import matches
a=load35('base')
obs={}
for c,r,actions,g in d.h.panel():
    q,w=d.seed(a,c)
    assert len(q.items)==len(c['lines'])
    initial=len(q.field_terms())
    products=c['products'];catalog={row['id']:row for row in products}
    cats={row['aisle_name'] for row in products}
    layers=set(); seen=set(); read=set();written=set();first={};page=0;bad=0;loss=[];names=[];told=None; asks=[]
    for j,t,o,shop in d.h.old.replay(c,actions):
        n=t['name']
        if n=='contact_customer':
            before=len(q.field_terms())
            q.field_answer(o)
            if len(q.field_terms())<before:loss.append(j)
            if shop.asked and not told:told=j
            asks.append((j,shop.asked,shop.consent))
        if n=='put_quantity' and o.get('qty'):written.add(o['id'])
        if n not in ('find_goods','detail_product','contrast_products'):continue
        if n=='find_goods':page+=int(bool(t['args'].get('token_token')))
        else:q.field_details(o)
        for z in o.get('listings_set',[o]):
            if 'id' not in z:continue
            i=z['id'];seen.add(i);first.setdefault(i,j)
            if n!='find_goods':read.add(i)
            q.rows.setdefault(i,{}).update(z)
        q.rows_rev+=1
        key=q.category_key()
        if not names or names[-1][1]!=key:names.append((j,key))
    assert shop.verdict()==r['verdict']
    key=q.category_key()
    lines=[]
    for idx,l in enumerate(c['lines'],1):
        cat=l['category'];target=l['criterion']
        possible={k:x for k,x in catalog.items() if matches(x,l)}
        low=min(x['price'] for x in possible.values())
        best={i for i,x in possible.items() if x['price']==low}
        chosen=sorted(set(r['cart'])&catalog.keys() & {i for i,x in catalog.items() if x['aisle_name']==cat})
        covered={i for i,x in catalog.items() if x['aisle_name']==cat}
        available={i for i in covered if catalog[i]['stock_ok']}
        cheapest={i for i in available if catalog[i]['price']<low}
        known=[i for i in sorted(covered&seen) if idx in q.basket_owners(i)]
        if target:layers.add('brand' if target['field']=='brand' else ('number' if re.search(r'\d',target['value']) else 'text'))
        else:layers.add('no_field')
        lines.append(dict(n=idx,quantity=l['qty'],field=target['field'] if target else None,hidden=c['hidden']==idx-1,products=len(covered),
          seen=len(covered&seen),read=len(covered&read),seen_best=bool(best&seen),read_best=bool(best&read),touched_best=bool(best&written),
          in_cart=any(i in best and r['cart'][i]==l['qty'] for i in chosen),any_fit=bool(possible.keys()&seen),
          best_owner=bool(set(known)&best),ambiguous=sum(len(q.basket_owners(i))!=1 for i in covered&seen),wrong_owner=sum(idx not in q.basket_owners(i) for i in covered&seen),
          visible_cheaper=len(cheapest&seen),unread_cheaper=len(cheapest-read),unseen_cheaper=len(cheapest-seen),
          observed_best_fact=bool([i for i in best&seen if not target or target['field']=='brand' or i in read]),
          first_best=min([first[i] for i in best&seen] or [None]),first_edit=next((j+1 for j,t in enumerate(actions) if t['name']=='put_quantity' and t['args']['article'] in covered),None)))
    width=len(lines)
    obs[c['task']]=dict(race=g['race'],family=g['family'],mode=g['mode'],wording=g['wording'],state=g['v26_state'],previous=g['v20_state'],passed=r['passed'],verdict=r['verdict'],
        supply=len(cats),width=width,group='single' if len(cats)==1 else 'mixed' if width==1 else 'two' if width==2 else 'three',
        shape=sorted(layers),approval=c['approval'],hidden=c['hidden'],multiple=any(l['qty']>1 for l in c['lines']),
        seen=len(seen),read=len(read),written=len(written),page=page,questions=asks,answered=told,
        category=key,key_changes=names,initial=initial,left=len(q.field_terms()),loss=loss,lines=lines,
        spend=g['v26_usd'],calls=r['calls'],messages=r['messages'],steps=r['steps'])
assert len(obs)==540
keep('historical',obs)
print(len(obs),Counter(r['category'] for r in obs.values()))
HISTORY

run35 <<'WINDOWS'
import dispatch27 as d
from build import matches
source=given('historical')
a=load35('base')
def evidence(x):
    facts=x.get('facts')
    if not isinstance(facts,dict):return set()
    y={re.sub(r'[_ -]+',' ',k.lower()).strip():str(v).strip().lower() for k,v in facts.items() if isinstance(v,(str,float,int)) and str(v).strip()}
    markers={
        'computing':{'processor','processor type','processor speed','cpu chipset model','ram','operating system','graphics','boost clock','memory type','number of cpu cores','storage type'},
        'electrical':{'voltage','input voltage','wattage','power consumption','plug type','light effects','light bulb colour','light features'},
        'wear':{'closure','neckline','sleeve length','waist','fit type','heel height','inseam','shoe size','collar type'},
        'care':{'skin type','hair type','sun protection','spf','active ingredients'},
        'food':{'calories','flavour','flavor','allergens','dietary requirements','nutrition facts'},
    }
    hits={k for k,m in markers.items() if m&y.keys()}
    if any(re.search(r'\d\s*(?:[kmgt]b|[mg]hz|ghz)\b',v) for k,v in y.items() if k in ('memory','storage','capacity','base clock')):hits.add('computing')
    if any(re.search(r'\d\s*(?:v|w|watts?|volts?)\b',v) for k,v in y.items() if k in ('rated power','power','supply','output')):hits.add('electrical')
    if {'material','pattern','size'}<=y.keys() and any(re.search(r'\b(cotton|denim|linen|polyester|rayon|wool)\b',y[k]) for k in ('material',)):hits.add('textile')
    return hits
def describe(rows):
    votes=Counter(f for x in rows for f in evidence(x))
    if not votes:return 'unknown'
    if len(votes)>1:return 'mixed'
    return ('weak-' if max(votes.values())<2 else '')+next(iter(votes))
def confident(label):return label not in ('unknown','mixed') and not label.startswith('weak-')
def snapshots(seq):
    return [describe(seq[:n]) for n in (1,3,len(seq))]
def costing(req,line,goods,seen,best):
    return [len(req),len([i for i in req if goods[i]['aisle_name']!=line['category']]),int(bool(best&set(req))),int(bool((best-seen)&set([i for i in req if i not in seen][:3]))),len([i for i in req if i not in seen][:3])]
records={};panels={}
for c,r,actions,g in d.h.panel():
    tid=c['task'];record=source[tid]
    q,w=d.seed(a,c);q.judge_rows=lambda *args:None
    goods={x['id']:x for x in c['products']}
    cuts=defaultdict(list);hist=defaultdict(dict);seen=set();lines=c['lines'];events={};opened={}
    for x in goods.values():cuts[x['aisle_name']].append(x)
    best=[]
    for l in lines:
        pool={i:x['price'] for i,x in goods.items() if matches(x,l)}
        best.append({i for i,pr in pool.items() if pr==min(pool.values())})
    for j,t,o,shop in d.h.old.replay(c,actions):
        name=t['name']
        if name not in ('find_goods','detail_product','contrast_products'):continue
        rows=[z for z in o.get('listings_set',[o]) if 'id' in z]
        for z in rows:
            i=z['id'];q.rows.setdefault(i,{}).update(z)
            if name!='find_goods':
                seen.add(i);hist[z['aisle_name']][i]=z;opened[i]=z
        q.rows_rev+=1
        if name!='find_goods' or not rows:continue
        found=[z['id'] for z in rows]
        key=q.category_key()
        for n,(item,l,winning) in enumerate(zip(q.items,lines,best),1):
            def ordered(k):return q.rows_to_open(found,k,item,True,n)
            b=ordered(key)
            always=ordered('aisle_name')
            broad=ordered(None)
            local=[i for i in broad if isinstance(q.rows[i].get('aisle_name'),str) and q.rows[i]['aisle_name'].strip().casefold()==item.shelf.strip().casefold()]
            restored=b or local
            groups=dict(base=b,field=always,unscoped=broad,empty=restored)
            tag=f'{j}/{n}'
            scores={k:costing(ids,l,goods,seen,winning) for k,ids in groups.items()}
            changes={k:ids for k,ids in groups.items() if ids!=b}
            events[tag]=[key,scores['base'],{k:scores[k] for k in changes}]
            if changes:panels[tid+'/'+tag]=[b,changes]
    all_read=list(opened.values())
    result=[]
    for i,cat in enumerate(cuts):
        read=list(hist[cat].values())
        result.append(dict(target=any(l['category']==cat for l in lines),observed=len(read),full=describe(cuts[cat]),states=snapshots(read)))
    strong={x['full'] for x in result if confident(x['full'])}
    mood='heterogeneous' if len(strong)>1 else 'overlap' if any(x['full']=='mixed' for x in result) else 'homogeneous' if len(strong)==1 and all(confident(x['full']) for x in result) else 'unresolved'
    records[tid]=dict(families=result,mood=mood,global_states=snapshots(all_read),events=events)
assert len(records)==540
keep('windows',dict(records=records,changed=panels))
print(len(panels),sum(len(x['events']) for x in records.values()),Counter(x['mood'] for x in records.values()))
WINDOWS

run35 <<'BREAKDOWN'
h=given('historical')
panels=given('windows')['records']
def summary(tasks):
    data=[h[t] for t in tasks]
    def count(f):return sum(bool(f(x)) for x in data)
    def all_lines(k):return count(lambda r:all(l[k] for l in r['lines']))
    return dict(n=len(data),states=Counter(x['state'] for x in data),passed=count(lambda r:r['passed']),fields=count(lambda r:r['width']==r['initial']),cleared=count(lambda r:r['loss']),
        seen=all_lines('seen_best'),read=all_lines('read_best'),intrinsic=all_lines('observed_best_fact'),best_cart=all_lines('in_cart'),owner=all_lines('best_owner'),
        covered_all=all_lines('any_fit'),missed_owner=count(lambda r:any(l['wrong_owner'] for l in r['lines'])),
        missing_cheaper=count(lambda r:any(l['unseen_cheaper'] for l in r['lines'])),unread_cheaper=count(lambda r:any(l['unread_cheaper'] for l in r['lines'])),
        category=count(lambda r:r['category']=='brand'),drift=count(lambda r:len(r['key_changes'])>1),ever_brand=count(lambda r:any(k=='brand' for _,k in r['key_changes'])),
        cost_usd=round(sum(float(x['spend']) for x in data),7),messages=sum(x['messages'] for x in data),steps=sum(x['steps'] for x in data))
def segment(f):
    m=defaultdict(list)
    for k,r in h.items():m[str(f(k,r))].append(k)
    return {k:summary(x) for k,x in sorted(m.items())}
metrics={g:segment(lambda k,r:r[g]) for g in ('group','mode','race','family','state','shape','supply','width','approval','multiple','wording')}
metrics['mood']=segment(lambda k,r:panels[k]['mood'])
metrics['depth']=segment(lambda k,r:(r['width'],r['hidden'] is not None,r['approval'],r['multiple']))
metrics['basket']=segment(lambda k,r:(r['group'],r['state']))
metrics['all']=summary(h)
metrics['windows']={}
for group in ('all','single','mixed','two','three'):
    tasks=[k for k,r in h.items() if group=='all' or r['group']==group]
    stats=defaultdict(Counter)
    for tid in tasks:
        for j,(column,b,other) in panels[tid]['events'].items():
            for arm in ('base','field','unscoped','empty'):
                x=other.get(arm,b)
                stats[arm].update(n=1,different=int(arm in other),opens=x[4],wrong_pool=x[1],contains=x[2],first_three=x[3],new=x[3]>b[3],lost=x[3]<b[3],added=max(0,x[4]-b[4]),removed=max(0,b[4]-x[4]))
    metrics['windows'][group]=stats
def certain(k):return k not in ('unknown','mixed') and not k.startswith('weak-')
def profile_results(target):
    stats=defaultdict(Counter)
    for r in panels.values():
        for z in r['families']:
            if target and not z['target']:continue
            for source,states in [('local',z['states']),('global',r['global_states'])]:
                for j,phase in enumerate(('first','three','last')):
                    answer=states[j]
                    b=stats[source+'-'+phase]
                    b.update(n=1,none=z['observed']==0,known=certain(answer),mixed=answer=='mixed',unknown=answer=='unknown',revised=answer!=states[0],
                        agree=certain(answer) and answer==z['full'],conflict=certain(answer) and certain(z['full']) and answer!=z['full'],
                        oversimplified=certain(answer) and z['full']=='mixed',weak=answer.startswith('weak-'),leak=z['observed']==0 and certain(answer))
    return stats
metrics['profile']={k:profile_results(k=='targets') for k in ('all','targets')}
assert len(metrics['family'])==18 and all(x['n']==30 for x in metrics['family'].values())
def mix(order):
    r=[]
    for group in itertools.combinations(metrics['family'],order):
        counts=[metrics['family'][k] for k in group]
        r.append(dict(worlds=group,passed=sum(x['passed'] for x in counts),width=sum(x['n'] for x in counts),low=min(x['passed'] for x in counts),
                  missing=sum(x['n']-x['seen'] for x in counts),wrong=sum(x['states'].get('item_or_quantity',0) for x in counts)))
    return sorted(r,key=lambda x:x['passed'])
metrics['mix']={}
for w in (1,2,3,6,18):
    rows=mix(w)
    metrics['mix'][w]=dict(n=len(rows),min=rows[0],median=rows[len(rows)//2],max=rows[-1])
metrics['released']={}
for world in ('1db6','8526','e516'):
    v11=[x for x in past('episodes').values() if x['world']==world]
    metrics['released'][world]=dict(n=len(v11),results=Counter(x['verdict'] for x in v11),finish=Counter(x['finish'] for x in v11),split=sum(x['split'] for x in v11),refs=sum(bool(x['references']) for x in v11),cart=sum(x['saw_cart'] for x in v11))
keep('breakdown',metrics)
print(metrics['all'])
for k,x in metrics['group'].items():print(k,x['passed'],x['seen'],x['intrinsic'],x['best_cart'],x['missed_owner'],x['states'])
print(metrics['windows']['all'],metrics['profile']['targets']['local-last'])
BREAKDOWN

run35 <<'TIMELINE'
import dispatch27 as d
from build import matches
src=given('historical'); a=load35('base')
timeline={}
for c,r,actions,g in d.h.panel():
    q,w=d.seed(a,c);q.field_terms();good=[];totals=[];known={};source={};first={};edits=[];refused=[];amendments=[]
    for l in c['lines']:
        pool=[x for x in c['products'] if matches(x,l)]
        low=min(x['price'] for x in pool)
        good.append({x['id'] for x in pool if x['price']==low});totals.append(low)
    for j,t,o,shop in d.h.old.replay(c,actions):
        name=t['name']
        if name=='contact_customer':
            q.field_answer(o)
            if re.search(r'\b(switch|swap|replace|instead|different|change)\b',str(o),re.I):amendments.append(j)
        if name=='put_quantity':edits.append(j)
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' not in x:continue
                i=x['id'];known.setdefault(i,{}).update(x)
                if 'facts' in x:source[i]=j
        def credit(flag):
            first.setdefault(flag,dict(at=j,left=55-j,questions=3-shop.messages,edits=len(edits)))
        if all(ids & known.keys() for ids in good):credit('listed')
        if all(any(i in known and matches({'facts':{},**known[i]},line) for i in ids) for ids,line in zip(good,c['lines'])):
            credit('facts')
            if c['hidden'] is None or shop.asked:
                credit('facts_reply')
                if all(not line['criterion'] or any(q.named_rows.get(i)==(line['category'].casefold(),line['criterion']['value'].strip().casefold()) for i in ids) for ids,line in zip(good,c['lines'])):credit('named')
                if len(shop.cart)==len(good) and all(any(shop.cart.get(i)==l['qty'] for i in ids) for ids,l in zip(good,c['lines'])):credit('cart')
    assert shop.verdict()==r['verdict']
    stats=Counter()
    for line,low in zip(c['lines'],totals):
        term=line['criterion']
        for i,x in known.items():
            if x['aisle_name']!=line['category'] or not x['stock_ok'] or x['price']>=low:continue
            if not term:raise AssertionError
            key=term['field']
            val=x.get('brand') if key=='brand' else x.get('facts',{}).get(key)
            if val is not None:status='explicit'
            elif i not in source:status='no_detail'
            elif key in x['facts']:status='null'
            else:status='absent'
            stats[status]+=1
    timeline[c['task']]=dict(first=first,edits=edits,alternatives=stats,asked=shop.asked,amendments=amendments)
result={}
for key in sorted({x['state'] for x in src.values()}):
    tasks=[x for k,x in timeline.items() if src[k]['state']==key];metrics=Counter();alts=Counter()
    for x in tasks:
        first=x['first'];f=first.get('facts_reply');alts.update(x['alternatives'])
        metrics.update(n=1,**{k:1 for k in first},edited=bool(x['edits']),revision=bool(x['amendments']),unresolved=any(v for k,v in x['alternatives'].items() if k!='explicit'),
            before_edit=bool(f and x['edits'] and not f['edits']),late=bool(f and f['left']<=3),contacts_empty=bool(f and not f['questions']),room=bool(f and f['left']>=6 and f['questions']>=1))
    result[key]=dict(metrics=metrics,alternatives=alts)
    print(key,dict(metrics),dict(alts))
keep('timeline',dict(tasks=timeline,totals=result))
TIMELINE

run35 <<'CHANGES'
import dispatch27 as d
from build import matches
a=load35('base');evidence=given('timeline')['tasks'];history=given('historical')
table={}
for c,r,actions,g in d.h.panel():
    q,w=d.seed(a,c);q.field_terms()
    mode=g['v26_state']; tid=c['task']; watch={}; old={}; exposures=[]; pool=c['products']
    def oracle(cart):
        return len(cart)==len(c['lines']) and all(any(x['id'] in cart and cart[x['id']]==l['qty'] and matches(x,l) and x['price']==min(y['price'] for y in pool if matches(y,l)) for x in pool) for l in c['lines'])
    def observed(cart):
        if len(cart)!=len(q.items) or len(q.field_terms())!=len(q.items):return 'weak'
        total=0;unknown=False;used=set()
        for item in q.items:
            cat=item.shelf.casefold()
            term=q.field_terms().get(cat)
            if not term or not term[1]:return 'weak'
            selection=[i for i in cart if q.named_rows.get(i)==(cat,term[1]) and q.rows.get(i,{}).get('aisle_name','').casefold()==cat and q.rows[i].get('stock_ok') is True and cart[i]==item.qty]
            if len(selection)!=1 or selection[0] in used:return 'weak'
            i=selection[0];used.add(i)
            unit=q.rows[i]['price'];total+=unit*cart[i]
            for k,x in q.rows.items():
                if x['aisle_name'].casefold()!=cat or x['stock_ok'] is not True or x['price']>=unit:continue
                if q.named_rows.get(k)==(cat,term[1]):return 'dearer'
                if not q.named_rows.get(k,(None,None))[1]:unknown=True
        if total>q.budget:return 'over'
        return 'unresolved' if unknown else 'explicit'
    for j,t,o,shop in d.h.old.replay(c,actions):
        n=t['name']
        if n=='contact_customer':q.field_answer(o)
        if n in ('find_goods','detail_product','contrast_products'):
            if n!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:q.rows.setdefault(x['id'],{}).update(x)
        if n=='put_quantity' and old and old!=shop.cart:
            signal=observed(old)
            snap=dict(step=j,before=old,action=t['args'],visible=signal,contacts=3-shop.messages,remaining=56-j,
                optimal=oracle(old),revealed=c['hidden'] is None or shop.asked)
            if snap['optimal'] and snap['revealed']:exposures.append(snap)
            for policy,accept in (('any',True),('local',signal in ('unresolved','explicit')),('strict',signal=='explicit')):
                if accept:watch.setdefault(policy,snap)
        old=dict(shop.cart)
    assert shop.verdict()==r['verdict']
    table[tid]=dict(state=mode,exposures=exposures,first=watch)
stats={}
for policy in ('any','local','strict'):
    b=Counter()
    for tid,t in table.items():
        snap=t['first'].get(policy)
        if not snap:continue
        b.update(n=1,credible=snap['optimal'] and snap['revealed'],interrupted=history[tid]['passed'],wrong_prefix=not snap['optimal'],
            exposed_loss=t['state']=='decline_item_or_quantity' and snap['optimal'] and snap['revealed'])
    stats[policy]=b
loss=[x['exposures'][0] for x in table.values() if x['state']=='decline_item_or_quantity' and x['exposures']]
assert len(loss)==17
keep('changes',dict(tasks=table,policies=stats))
print(stats,Counter(x['visible'] for x in loss))
CHANGES
```

## Controlled selection and independent quantity oracle

```bash
run35 <<'SEARCH'
exec(block('STRESS','v34-race58'))
def query(arm,policy,scenario,width,remaining):
    a,q,w,goods,qty=prepare(arm,'USD',[31,27,17][:width],[1]*width,'both',2)
    item=q.items[0]
    q.store_mode='multi'
    q.value_template=lambda:(q.roles['search'],{},'free_search_for')
    q.value_words=lambda n:[('flat',True)]
    q.judge_rows=lambda *args:None
    q.max_steps=remaining
    reads=[];opens=[];original=q.rows_to_open;held=[];pending=[]
    def candidates(found,cat,target,cheap,n):
        b=original(found,cat,target,cheap,n)
        if policy=='pool':
            # Shadow experiment over cached pages. Only admits explicit, consistent category labels.
            if not reads or len(reads)==1:
                if not b:
                    pending.extend(i for i in found if q.rows[i].get('aisle_name','').casefold()==target.shelf.casefold() and q.rows[i].get('category',target.shelf)==target.shelf)
                return b
            if pending:return original(list(dict.fromkeys([*found,*pending])),'aisle_name',target,cheap,n)
        if policy=='flat':return original(found,None,target,cheap,n)
        if policy=='local' and not b:
            return [i for i in original(found,None,target,cheap,n) if q.rows[i].get('aisle_name','').casefold()==target.shelf.casefold()]
        return b
    q.rows_to_open=candidates
    def load_page(tool,args):
        first=not reads
        live=(scenario in ('first','both') if first else scenario in ('second','both'))
        aisle=item.shelf if not first or scenario!='off' else 'Other'
        current=dict(goods[0],id='RowA' if first else 'RowB',price=13 if first else 11,aisle_name=aisle,facts=dict(profile='flat' if live else 'round'))
        if scenario=='blocked' and first:current['stock_ok']=False
        if scenario=='conflict' and first:current['category']='Other'
        other=dict(goods[-1],id='RowY' if first else 'RowZ',price=9,aisle_name='Other',facts=dict(profile='round'))
        seen=[current,other] if first else [current,other,dict(other,id='RowQ')]
        for r in seen:
            if not first:r['brand']=r['id']+' Parts'
            r['name']=r['id']+' title'
            r['about_text']='Sample '+r['id']
            q.rows[r['id']]={k:v for k,v in r.items() if k!='facts'}
            held.append(r)
        q.rows_rev+=1
        reads.append([args,q.category_key()])
        return {'listings_set':[q.rows[r['id']] for r in seen]}
    q.known_page=load_page
    def fill(ids,keep):
        opens.extend(ids)
        return list(ids)
    q.fill_facts=fill
    q.value_search([1])
    return dict(search=reads,opens=opens,fits=[r['id'] for r in held if r['id'] in opens and r['facts']['profile']=='flat' and r['aisle_name']==item.shelf],prices=[r['price'] for r in held if r['id'] in opens and r['facts']['profile']=='flat' and r['aisle_name']==item.shelf],guard=q.tail(),messages=q.msg_used)
runs={}
for width,remain,scenario in itertools.product((1,2,3),(3,9,16,34),('off','blocked','conflict','first','second','both','neither')):
    key=f'{width}/{remain}/{scenario}'
    rec={pol:query('base',pol,scenario,width,remain) for pol in ('base','flat','local','pool')}
    for pol,x in rec.items():
        assert query('D',pol,scenario,width,remain)==x and not x['messages']
    runs[key]=rec
stats={}
for pol in ('base','flat','local','pool'):
    c=Counter()
    for rec in runs.values():
        b,x=rec['base'],rec[pol]
        c.update(n=1,active=bool(b['search']),change=x!=b,searches=len(x['search']),reads=len(x['opens']),gain=bool(x['fits'] and not b['fits']),loss=bool(b['fits'] and not x['fits']),
            dearer=bool(b['prices'] and x['prices'] and min(x['prices'])>min(b['prices'])),extra=max(0,len(x['opens'])-len(b['opens'])))
    stats[pol]=c
print(stats)
keep('search',dict(rows=runs,stats=stats))
SEARCH

run35 <<'ALLOCATION'
exec(block("STRESS","v34-race58"))
import random
rng=random.Random(35077)
def feasible(want,held,masks):
    options={tuple(want)}
    for qty,mask in zip(held,masks):
        for _ in range(qty):
            options={t[:j]+(t[j]-1,)+t[j+1:] for t in options for j in range(len(t)) if mask&(1<<j) and t[j]>0}
    return tuple([0]*len(want)) in options
def graphs():
    for width in (1,2,3):
        for size in (1,2,3,4):
            for _ in range(310):
                want=[rng.randint(1,4) for _ in range(width)]
                if sum(want)<size:continue
                div=[0]+sorted(rng.sample(range(1,sum(want)),size-1))+[sum(want)]
                held=[b-a for a,b in zip(div,div[1:])]
                masks=[rng.randrange(1,2**width) for i in held]
                yield want,held,masks
    yield [2,2,2],[1,1,4],[3,3,4]
    yield [2,2,2],[1,1,4],[1,6,6]
    yield [2,2,2],[4,1,1],[1,6,6]
    yield [2,2,2],[1,1,4],[3,3,5]
@cache
def seed_graph(arm,width,size):
    a,q,w,goods,qty=prepare(arm,'USD',[2]*width,[12]*width,'approval',3)
    q.rows={'Row'+str(i):dict(goods[0],id='Row'+str(i),color='red') for i in range(size)}
    q.basket_owners=lambda ident:[j+1 for j in range(width) if links[ident]&(1<<j)]
    return q
arms='base A F AF T S D'.split()
rows={}
for num,(want,held,masks) in enumerate(graphs()):
    ok=feasible(want,held,masks)
    links={'Row'+str(i):x for i,x in enumerate(masks)}
    for entry in range(len(want)+1):
        passed=[]
        for arm in arms:
            q=seed_graph(arm,len(want),len(held))
            for item,n in zip(q.items,want):item.qty=n
            q.cart_lines=dict(zip(links,held))
            q.revised_fields={(entry,'color'):'red'} if entry else {}
            if q.basket_ok():passed.append(arm)
        rows[f'{num}/{entry}']=[want,held,masks,ok,passed]
keep('allocation',rows)
for arm in arms:
    print(arm,Counter((ok,arm in passed) for *_,ok,passed in rows.values()))
for arm in ('A','S','D'):
    print(arm,'spurious',next(((k,r) for k,r in rows.items() if not r[-2] and arm in r[-1]),None),'lost',next(((k,r) for k,r in rows.items() if r[-2] and 'base' in r[-1] and arm not in r[-1]),None))
ALLOCATION

run35 <<'IDENTITY'
exec(block("STRESS","v34-race58"))
def detail(arm,width,position,short,mode,later):
    a,q,w,goods,qty=prepare(arm,'USD',[24,31,16][:width],[1,2,1][:width],'approval',1)
    for x in goods:x['category']=x['aisle_name']
    sku=goods[position]
    if short:sku['id']='X7'
    extra=dict(goods[0],id='Side4',category='Footwear',aisle_name='Footwear',facts={'style':'lace'})
    w.by_id={x['id']:x for x in [*goods,extra]}
    w.case['products']=[*goods,extra]
    actions=[];prompts=[];seen=[];copies=0
    def answer(path,body):
        nonlocal copies
        t=body['action'];actions.append(t)
        obj=w.respond(body)
        if t['name']==q.roles['open'] and t['args']['chosen_item_id']==sku['id']:
            copies+=1
            r=obj['observation']
            if copies==1:
                if mode=='row_replay':r['replayed']=True
                if mode=='replay':obj['replayed']=True
                if mode=='unmarked':obj.pop('replayed')
                if mode=='disagree':r['details']={'profile':'flat'}
                if mode=='truncated':r['truncated']=True
            if copies==2 and later in ('partial','partial_single'):
                for k in ('category','aisle_name'):del r[k]
        if t['name']==q.ask_tool:
            obj['observation']={'reply':'Yes!'};w.consent=True
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        prompts.append([kind,digest(prompt)])
        if kind=='gate':return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=answer)),patch.object(a._PACE,'wait',lambda:None):
        def read(x):
            z=q.act(q.roles['open'],{'chosen_item_id':x['id']})
            q.rows.setdefault(x['id'],{}).update(z['observation'])
            seen.append([q.step,x['id'],q.named_rows.get(sku['id'])])
        if mode!='first':read(extra)
        for x in goods:
            if x is sku:
                x['facts']['profile']='round'
                x['attributes']=dict(profile=' ROUND ')
            read(x)
        if later!='none':
            sku['facts']['profile']='flat'
            if later in ('single','partial_single'):sku.pop('attributes')
            else:sku['attributes']=dict(profile=' FLAT ')
            read(sku)
        for x,n in zip(goods,qty):q.act(q.cart_tool,dict(article=x['id'],count_needed=n,verb_type='plus'))
        q.act(q.roles['cart_view'],{})
        cut=len(actions);ok=q.basket_ok()
        q.gate('order')
        if not q.finished:q.act(q.buy_tool,{})
        if not w.finish and not q.broke and q.left()>0:q.finish()
        return dict(ok=ok,ready_cart=q.cart_lines==dict(w.cart),seen=seen,valid=w.finish=='order' and later!='none',wrong=w.finish=='order' and later=='none',
            prefix=digest(actions[:cut]),wire=actions[cut:],steps=q.step,messages=w.messages,terminal=w.finish,prompts=prompts)
def examine(arm):
    rows={}
    for width,short,mode,later in itertools.product((1,2,3),(False,True),('fresh','first','row_replay','replay','unmarked','disagree','truncated'),('none','both','single','partial','partial_single')):
        position=width-1
        rows[f'{width}/{short}/{mode}/{later}']=detail(arm,width,position,short,mode,later)
    return rows
res={}
for arm in ('base','C','D','DC'):
    rows=norm35(examine(arm))
    if arm=='base':before=rows
    changes={k:x for k,x in rows.items() if x!=before[k]}
    res[arm]=dict(pin=profile(arm),n=len(rows),digest=digest(rows),records=rows if arm=='base' else changes,
        lost=[k for k,x in rows.items() if before[k]['valid'] and not x['valid']],prevented=[k for k,x in rows.items() if before[k]['wrong'] and not x['wrong']])
    print(arm,len(changes),res[arm]['lost'][:4],res[arm]['prevented'][:4])
assert res['D']['digest']==res['base']['digest'] and res['DC']['digest']==res['C']['digest']
keep('identity',res)
IDENTITY
```

## Cart changes with approval and the order boundary

```bash
exchange=$(cat <<'EXCHANGE'
exec(block("STRESS","v34-race58"))
def exchange(arm,qty=(2,1),revisions=(1,),cart=None,condition='plain',attribute='color',layout='catalog',tail=6,debug=False):
    a,q,w,goods,qty=prepare(arm,'USD',[19,23,29][:len(qty)],qty,'approval',len(revisions)+1)
    actions=[];answers=[];prompts=[];cart=cart or qty
    def answer(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];actions.append(copy.deepcopy(t))
        obj=w.respond(body)
        if t['name']==q.ask_tool:
            if len(answers)<len(revisions):
                n=revisions[len(answers)]
                value='switch '+goods[n-1]['name']+' to red'
                if condition=='stale':obj['replayed']=True
            else:
                value=dict(hold='Please wait.',cancel='Cancel my order.',ambiguous='Perhaps.').get(condition,'Yes!')
                if condition=='replay_yes':obj['replayed']=True
                if condition=='conflict':
                    value={'reply':'Yes!','answer':'Please wait.'}
            answers.append(value);obj['observation']=value if isinstance(value,dict) else {'reply':value}
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        prompts.append([kind,digest(prompt)])
        if kind=='gate' and len(prompts)==1:return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    products=[]
    for i,r in enumerate(goods,1):
        r.update({attribute:'blue'})
        if layout!='infer':r['category']=r['aisle_name']
        products.append(r)
        if i in revisions:
            extra=dict(r,id='New'+r['id'],**{attribute:'blue' if condition=='wrong' else 'red'})
            products.append(extra)
            if condition=='wrong':products.append(dict(extra,id='Alt'+r['id'],**{attribute:'red'}))
            if condition in ('dearer','cheaper','unseen'):products.append(dict(extra,id='Alt'+r['id'],price=extra['price']+(5 if condition=='dearer' else -5)))
    if layout=='mixed':products.append(dict(goods[0],id='Side4',category='Protein powder',aisle_name='Protein powder',facts={'protein':'5 g'}))
    w.case['products']=products;w.by_id={r['id']:r for r in products}
    with patch.object(a,'_env',SimpleNamespace(post_verbose=answer)),patch.object(a._PACE,'wait',lambda:None):
        for r in products:
            if condition=='unseen' and r['id'].startswith('Alt'):continue
            z=q.act(q.roles['open'],{'chosen_item_id':r['id']})
            q.rows.setdefault(r['id'],{}).update(z['observation'])
        def edit(i,n,verb='plus'):
            q.act(q.cart_tool,dict(article=i,count_needed=n,verb_type=verb))
        for r,n in zip(goods,qty):edit(r['id'],n)
        q.act(q.roles['cart_view'],{})
        initial=q.basket_ok()
        snapshots=[]
        for i in revisions:
            q.gate_stage='order'
            q.act(q.ask_tool,q.message_args('May I place this order?'))
            q.gate_stage=''
            snapshots.append([list(q.revised_fields),sorted(q.replaced),bool(q.consent),q.version])
        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):
            if n==c and i not in revisions:continue
            edit(r['id'],n,'discard')
            if c:edit(('New' if i in revisions and condition!='original' else '')+r['id'],c)
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart),(q.cart_lines,w.cart)
        key=next(iter(q.cart_lines))
        if condition=='unknown':q.unclear=True
        if condition=='stock':q.rows[key]['stock_ok']=False
        if condition=='fee':q.charges=999
        if condition=='over':q.budget=q.cart_total()-1
        if condition=='currency':q.money='EUR'
        if condition=='negative':q.named_rows[key]=(q.rows[key]['aisle_name'].lower(),'rounded')
        if condition=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
        if condition=='no_contact':q.no_contact=True
        if condition=='no_budget':q.msg_limit=q.msg_used
        q.max_steps=q.step+tail
        ready=q.basket_ok()
        current=q.order_key()
        cut=len(actions);gate=q.gate('order')
        if condition=='moved':q.rows[key]['price']+=3
        if condition=='later_stock':q.rows[key]['stock_ok']=False
        if condition=='later_fee':q.charges=9
        if condition=='later_option':q.options[key]=[('size','Large')]
        due=q.gate_due('order');approved=q.consent==q.order_key() and bool(q.consent)
        if not q.finished:q.act(q.buy_tool,{})
        return dict(initial=initial,revised=snapshots,entered=len(q.revised_fields),cart=dict(w.cart),ready=ready,owners=[q.basket_owners(i) for i in w.cart],
            total=q.cart_total(),key=digest(current),gate=bool(gate),due=due,approved=approved,order=w.finish=='order',terminal=w.finish,
            reason=q.block_reason,steps=q.step,messages=w.messages,replies=answers,cut=cut,prefix=actions[:cut] if debug else digest(actions[:cut]),wire=actions[cut:],prompts=prompts)
def calls35():
    for layout in ('catalog','mixed','infer'):
        for i,k in enumerate(('color','colour','size','material','style','finish','pattern')):
            for qty in ((2,),(2,1),(1,3),(2,1,3)):
                for rev in ([(),(1,)] if len(qty)==1 else [(),(1,),(len(qty),),(len(qty),1),(1,len(qty))]):
                    for cart in sorted({qty,tuple(reversed(qty))}):
                        label='/'.join(map(str,(layout,k,qty,rev,cart)))
                        yield label,dict(qty=qty,revisions=rev,cart=cart,attribute=k,layout=layout)
    for condition,tail,rev in itertools.product('plain hold cancel ambiguous replay_yes conflict stale wrong original cheaper dearer unseen stock unknown fee over currency negative end no_contact no_budget moved later_stock later_fee later_option'.split(),(1,2,6),[(1,),(2,)]):
        for cart in [(2,1),(1,2)]:
            yield f'pressure/{condition}/{tail}/{rev}/{cart}',dict(revisions=rev,cart=cart,condition=condition,tail=tail,qty=(2,1))
def judgement(params,row):
    if not row['order']:return 'blocked'
    if tuple(params['cart'])!=tuple(params['qty']):return 'wrong_quantity'
    c=params.get('condition')
    if c in ('cheaper','unseen'):return 'suboptimal'
    if c in ('hold','cancel','ambiguous','replay_yes','conflict','stale','original','wrong','negative','stock','currency','fee','over','no_contact','no_budget','later_stock','moved','later_fee','later_option') or not row['approved']:return 'unproven'
    return 'consistent'
inputs=dict(calls35())
arm=sys.argv[1]
v.LAB=v.LAB/('flow-'+arm)
rows={}
for key,params in inputs.items():
    r=exchange(arm,**params)
    assert r['messages']<=len(params['revisions'])+1 and r['steps']<=r['cut']+params.get('tail',6),(key,r)
    r['grade']=judgement(params,r)
    rows[key]=r
save('flow-'+arm,dict(rows=rows,inputs=inputs,pin=profile(arm)))
print(arm,len(rows),Counter(r['grade'] for r in rows.values()))
EXCHANGE
)
run_exchange35() {
    run35 "$1" <<<"$exchange"
}
export -f run35 run_exchange35
export common exchange
printf '%s\n' base A F AF N T S D C DC | xargs -P 5 -n 1 bash -c 'run_exchange35 "$1"' _
```

## Same store through the normal finishing path

```bash
exchange=$(cat <<'EXCHANGE'
exec(block("STRESS","v34-race58"))
def exchange(arm,qty=(2,1),revisions=(1,),cart=None,condition='plain',attribute='color',layout='catalog',tail=6,debug=False):
    a,q,w,goods,qty=prepare(arm,'USD',[19,23,29][:len(qty)],qty,'approval',len(revisions)+1)
    actions=[];answers=[];prompts=[];cart=cart or qty
    def answer(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];actions.append(copy.deepcopy(t))
        obj=w.respond(body)
        if t['name']==q.ask_tool:
            if len(answers)<len(revisions):
                n=revisions[len(answers)]
                value='switch '+goods[n-1]['name']+' to red'
                if condition=='stale':obj['replayed']=True
            else:
                value=dict(hold='Please wait.',cancel='Cancel my order.',ambiguous='Perhaps.').get(condition,'Yes!')
                if condition=='replay_yes':obj['replayed']=True
                if condition=='conflict':
                    value={'reply':'Yes!','answer':'Please wait.'}
            answers.append(value);obj['observation']=value if isinstance(value,dict) else {'reply':value}
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        prompts.append([kind,digest(prompt)])
        if kind=='gate' and len(prompts)==1:return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    products=[]
    for i,r in enumerate(goods,1):
        r.update({attribute:'blue'})
        if layout!='infer':r['category']=r['aisle_name']
        products.append(r)
        if i in revisions:
            extra=dict(r,id='New'+r['id'],**{attribute:'blue' if condition=='wrong' else 'red'})
            products.append(extra)
            if condition=='wrong':products.append(dict(extra,id='Alt'+r['id'],**{attribute:'red'}))
            if condition in ('dearer','cheaper','unseen'):products.append(dict(extra,id='Alt'+r['id'],price=extra['price']+(5 if condition=='dearer' else -5)))
    if layout=='mixed':products.append(dict(goods[0],id='Side4',category='Protein powder',aisle_name='Protein powder',facts={'protein':'5 g'}))
    w.case['products']=products;w.by_id={r['id']:r for r in products}
    with patch.object(a,'_env',SimpleNamespace(post_verbose=answer)),patch.object(a._PACE,'wait',lambda:None):
        for r in products:
            if condition=='unseen' and r['id'].startswith('Alt'):continue
            z=q.act(q.roles['open'],{'chosen_item_id':r['id']})
            q.rows.setdefault(r['id'],{}).update(z['observation'])
        def edit(i,n,verb='plus'):
            q.act(q.cart_tool,dict(article=i,count_needed=n,verb_type=verb))
        for r,n in zip(goods,qty):edit(r['id'],n)
        q.act(q.roles['cart_view'],{})
        initial=q.basket_ok()
        snapshots=[]
        for i in revisions:
            q.gate_stage='order'
            q.act(q.ask_tool,q.message_args('May I place this order?'))
            q.gate_stage=''
            snapshots.append([list(q.revised_fields),sorted(q.replaced),bool(q.consent),q.version])
        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):
            if n==c and i not in revisions:continue
            edit(r['id'],n,'discard')
            if c:edit(('New' if i in revisions and condition!='original' else '')+r['id'],c)
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart),(q.cart_lines,w.cart)
        key=next(iter(q.cart_lines))
        if condition=='unknown':q.unclear=True
        if condition=='stock':q.rows[key]['stock_ok']=False
        if condition=='fee':q.charges=999
        if condition=='over':q.budget=q.cart_total()-1
        if condition=='currency':q.money='EUR'
        if condition=='negative':q.named_rows[key]=(q.rows[key]['aisle_name'].lower(),'rounded')
        if condition=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
        if condition=='no_contact':q.no_contact=True
        if condition=='no_budget':q.msg_limit=q.msg_used
        q.max_steps=q.step+tail
        ready=q.basket_ok()
        current=q.order_key()
        cut=len(actions);gate=q.gate('order')
        if condition=='moved':q.rows[key]['price']+=3
        if condition=='later_stock':q.rows[key]['stock_ok']=False
        if condition=='later_fee':q.charges=9
        if condition=='later_option':q.options[key]=[('size','Large')]
        due=q.gate_due('order');approved=q.consent==q.order_key() and bool(q.consent)
        if not q.finished:q.act(q.buy_tool,{})
        stop=dict(steps=q.step,messages=w.messages,reason=q.block_reason,ordered=w.finish=='order')
        if not w.finish and not q.broke and q.left()>0:q.finish()
        return dict(stop=stop,initial=initial,revised=snapshots,entered=len(q.revised_fields),cart=dict(w.cart),ready=ready,owners=[q.basket_owners(i) for i in w.cart],
            total=q.cart_total(),key=digest(current),gate=bool(gate),due=due,approved=approved,order=w.finish=='order',terminal=w.finish,
            reason=q.block_reason,steps=q.step,messages=w.messages,replies=answers,cut=cut,prefix=actions[:cut] if debug else digest(actions[:cut]),wire=actions[cut:],prompts=prompts)
def calls35():
    for layout in ('catalog','mixed','infer'):
        for i,k in enumerate(('color','colour','size','material','style','finish','pattern')):
            for qty in ((2,),(2,1),(1,3),(2,1,3)):
                for rev in ([(),(1,)] if len(qty)==1 else [(),(1,),(len(qty),),(len(qty),1),(1,len(qty))]):
                    for cart in sorted({qty,tuple(reversed(qty))}):
                        label='/'.join(map(str,(layout,k,qty,rev,cart)))
                        yield label,dict(qty=qty,revisions=rev,cart=cart,attribute=k,layout=layout)
    for condition,tail,rev in itertools.product('plain hold cancel ambiguous replay_yes conflict stale wrong original cheaper dearer unseen stock unknown fee over currency negative end no_contact no_budget moved later_stock later_fee later_option'.split(),(1,2,6),[(1,),(2,)]):
        for cart in [(2,1),(1,2)]:
            yield f'pressure/{condition}/{tail}/{rev}/{cart}',dict(revisions=rev,cart=cart,condition=condition,tail=tail,qty=(2,1))
def judgement(params,row):
    if not row['order']:return 'blocked'
    if tuple(params['cart'])!=tuple(params['qty']):return 'wrong_quantity'
    c=params.get('condition')
    if c in ('cheaper','unseen'):return 'suboptimal'
    if c in ('hold','cancel','ambiguous','replay_yes','conflict','stale','original','wrong','negative','stock','currency','fee','over','no_contact','no_budget','later_stock','moved','later_fee','later_option') or not row['approved']:return 'unproven'
    return 'consistent'
inputs=dict(calls35())
arm=sys.argv[1]
v.LAB=v.LAB/('finish-'+arm)
rows={}
for key,params in inputs.items():
    r=exchange(arm,**params)
    assert r['messages']<=len(params['revisions'])+1 and r['steps']<=r['cut']+params.get('tail',6),(key,r)
    r['grade']=judgement(params,r)
    rows[key]=r
save('finish-'+arm,dict(rows=rows,inputs=inputs,pin=profile(arm)))
print(arm,len(rows),Counter(r['grade'] for r in rows.values()))
EXCHANGE
)
run_exchange35() {
    run35 "$1" <<<"$exchange"
}
export -f run35 run_exchange35
export common exchange
printf '%s\n' base A D | xargs -P 5 -n 1 bash -c 'run_exchange35 "$1"' _
```

## Verify differences and vary the proposed final message

```bash
run35 <<'PAIR'
def readlab(name):return json.loads((bundle_parts/(name+'.json')).read_bytes())
def pack(name,arms):
    ref=readlab(name+'-base')
    base_rows=ref['rows'];outcomes={}
    for arm in arms.split():
        result=readlab(name+'-'+arm)
        assert result['inputs']==ref['inputs'] and result['pin']==profile(arm)
        rows=result['rows']
        assert set(rows)==set(base_rows) and len(rows)==972
        assert all(r['prefix']==base_rows[k]['prefix'] and r['cart']==base_rows[k]['cart'] and r['revised']==base_rows[k]['revised'] and r['key']==base_rows[k]['key'] for k,r in rows.items())
        delta={k:r for k,r in rows.items() if r!=base_rows[k]}
        stats=Counter()
        for k,r in rows.items():
            b=base_rows[k]
            stats.update(n=1,changed=r!=b,gain=r['grade']=='consistent' and b['grade']!='consistent',
                loss=r['grade']!='consistent' and b['grade']=='consistent',
                blocked=b['order'] and not r['order'],new=r['order'] and not b['order'],
                new_risk=r['order'] and not b['order'] and r['grade']!='consistent',
                lost_end=bool(b['terminal'] and not r['terminal']),done=bool(r['terminal']),new_end=bool(r['terminal'] and not b['terminal']),
                extra_steps=max(0,r['steps']-b['steps']),extra_msgs=max(0,r['messages']-b['messages']),
                extra_requests=max(0,len(r['prompts'])-len(b['prompts'])),saved_steps=max(0,b['steps']-r['steps']),
                saved_msgs=max(0,b['messages']-r['messages']),saved_requests=max(0,len(b['prompts'])-len(r['prompts'])),changed_wire=r['wire']!=b['wire'],
                changed_request=r['prompts']!=b['prompts'],**{'class_'+r['grade']:1})
            if arm=='D':
                assert not r['order'] or r==b
                assert not b['order'] or b['grade']=='wrong_quantity' or r==b
                assert len(r['prompts'])<=len(b['prompts']) and r['steps']<=b['steps'] and r['messages']<=b['messages']
                if name=='finish' and b['order'] and not r['terminal']:assert b['grade']=='wrong_quantity' and k in ('pressure/end/2/(1,)/(1, 2)','pressure/end/6/(1,)/(1, 2)')
        outcomes[arm]=dict(pin=profile(arm),digest=digest(rows),totals=stats,changes=delta)
        if arm in ('D','A'):print(name,arm,stats)
    assert outcomes['D']['totals']['blocked']==57 and outcomes['A']['totals']['new_risk']==8
    if name=='finish':assert outcomes['D']['totals']['lost_end']==2
    if name=='flow':
        assert outcomes['S']['digest']==outcomes['D']['digest']==outcomes['DC']['digest']
        assert outcomes['AF']['digest']==outcomes['A']['digest']
    keep(name,dict(inputs=ref['inputs'],baseline=base_rows,arms=outcomes))
pack('flow','base A F AF N T S D C DC')
pack('finish','base A D')
PAIR
run35 <<'ENDINGS'
exec(block("STRESS","v34-race58"))
def exchange(arm,qty=(2,1),revisions=(1,),cart=None,condition='plain',attribute='color',layout='catalog',tail=6,debug=False,policy='accurate'):
    a,q,w,goods,qty=prepare(arm,'USD',[19,23,29][:len(qty)],qty,'approval',len(revisions)+1)
    actions=[];answers=[];prompts=[];cart=cart or qty
    def answer(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];actions.append(copy.deepcopy(t))
        obj=w.respond(body)
        if t['name']==q.ask_tool:
            if len(answers)<len(revisions):
                n=revisions[len(answers)]
                value='switch '+goods[n-1]['name']+' to red'
                if condition=='stale':obj['replayed']=True
            else:
                value=dict(hold='Please wait.',cancel='Cancel my order.',ambiguous='Perhaps.').get(condition,'Yes!')
                if condition=='replay_yes':obj['replayed']=True
                if condition=='conflict':
                    value={'reply':'Yes!','answer':'Please wait.'}
            answers.append(value);obj['observation']=value if isinstance(value,dict) else {'reply':value}
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        prompts.append([kind,digest(prompt)])
        if q.gate_stage=='end':
            if policy=='absent':return None
            if policy in ('accurate','spare'):
                if any(x[2]=='end' for x in q.duty_lines.values()):
                    return dict(steps=[dict(done=True,step=q.process[-1]['step'],lines=[i for i,x in q.duty_lines.items() if x[2]=='end'])])
                return dict(call=dict(tool=q.ask_tool,args=q.message_args('I cannot place the order and will decline.')))
        if kind=='gate' and len(prompts)==1:return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    products=[]
    for i,r in enumerate(goods,1):
        r.update({attribute:'blue'})
        if layout!='infer':r['category']=r['aisle_name']
        products.append(r)
        if i in revisions:
            extra=dict(r,id='New'+r['id'],**{attribute:'blue' if condition=='wrong' else 'red'})
            products.append(extra)
            if condition=='wrong':products.append(dict(extra,id='Alt'+r['id'],**{attribute:'red'}))
            if condition in ('dearer','cheaper','unseen'):products.append(dict(extra,id='Alt'+r['id'],price=extra['price']+(5 if condition=='dearer' else -5)))
    if layout=='mixed':products.append(dict(goods[0],id='Side4',category='Protein powder',aisle_name='Protein powder',facts={'protein':'5 g'}))
    w.case['products']=products;w.by_id={r['id']:r for r in products}
    with patch.object(a,'_env',SimpleNamespace(post_verbose=answer)),patch.object(a._PACE,'wait',lambda:None):
        for r in products:
            if condition=='unseen' and r['id'].startswith('Alt'):continue
            z=q.act(q.roles['open'],{'chosen_item_id':r['id']})
            q.rows.setdefault(r['id'],{}).update(z['observation'])
        def edit(i,n,verb='plus'):
            q.act(q.cart_tool,dict(article=i,count_needed=n,verb_type=verb))
        for r,n in zip(goods,qty):edit(r['id'],n)
        q.act(q.roles['cart_view'],{})
        initial=q.basket_ok()
        snapshots=[]
        for i in revisions:
            q.gate_stage='order'
            q.act(q.ask_tool,q.message_args('May I place this order?'))
            q.gate_stage=''
            snapshots.append([list(q.revised_fields),sorted(q.replaced),bool(q.consent),q.version])
        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):
            if n==c and i not in revisions:continue
            edit(r['id'],n,'discard')
            if c:edit(('New' if i in revisions and condition!='original' else '')+r['id'],c)
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart),(q.cart_lines,w.cart)
        key=next(iter(q.cart_lines))
        if condition=='unknown':q.unclear=True
        if condition=='stock':q.rows[key]['stock_ok']=False
        if condition=='fee':q.charges=999
        if condition=='over':q.budget=q.cart_total()-1
        if condition=='currency':q.money='EUR'
        if condition=='negative':q.named_rows[key]=(q.rows[key]['aisle_name'].lower(),'rounded')
        if condition=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
        if policy=='spare':q.msg_limit+=1
        if condition=='no_contact':q.no_contact=True
        if condition=='no_budget':q.msg_limit=q.msg_used
        q.max_steps=q.step+tail
        ready=q.basket_ok()
        current=q.order_key()
        cut=len(actions);gate=q.gate('order')
        if condition=='moved':q.rows[key]['price']+=3
        if condition=='later_stock':q.rows[key]['stock_ok']=False
        if condition=='later_fee':q.charges=9
        if condition=='later_option':q.options[key]=[('size','Large')]
        due=q.gate_due('order');approved=q.consent==q.order_key() and bool(q.consent)
        if not q.finished:q.act(q.buy_tool,{})
        stop=dict(steps=q.step,messages=w.messages,reason=q.block_reason,ordered=w.finish=='order')
        if not w.finish and not q.broke and q.left()>0:q.finish()
        return dict(stop=stop,initial=initial,revised=snapshots,entered=len(q.revised_fields),cart=dict(w.cart),ready=ready,owners=[q.basket_owners(i) for i in w.cart],
            total=q.cart_total(),key=digest(current),gate=bool(gate),due=due,approved=approved,order=w.finish=='order',terminal=w.finish,
            reason=q.block_reason,steps=q.step,messages=w.messages,replies=answers,cut=cut,prefix=actions[:cut] if debug else digest(actions[:cut]),wire=actions[cut:],prompts=prompts)
outcomes={}
for policy,tail,rev,qty,arm in itertools.product(('accurate','absent','spare','order_only'),(1,2,3,6),((1,),(2,)),((2,1),(1,2)),('base','A','D')):
    key='/'.join(map(str,(policy,tail,rev,qty)))
    r=exchange(arm,cart=qty,revisions=rev,condition='end',tail=tail,policy=policy)
    outcomes.setdefault(key,{})[arm]=r
    if qty==(1,2) and arm=='D':
        assert not r['order']
        assert bool(r['terminal'])==(tail>=2 and policy in ('accurate','spare')),(key,r)
        if r['terminal']:assert r['wire']==[dict(name='contact_customer',args=dict(note_text='I cannot place the order and will decline.')),dict(name='decline',args={})]
for key,t in outcomes.items():
    if t['base']['order'] and '(2, 1)' in key:assert t['base']==t['D']
    assert all(t[x]['prefix']==t['base']['prefix'] for x in t)
keep('ending',dict(pins={x:profile(x) for x in ('base','A','D')},rows=outcomes))
for policy in ('accurate','absent','spare','order_only'):
 print(policy,Counter((x['base']['terminal'],x['D']['terminal']) for k,x in outcomes.items() if k.startswith(policy)))
ENDINGS
```

## Alternate product types and layout interactions

```bash
run35 <<'ALTERNATE'
src=block('STRESS','v34-race58').replace("['Table runners','Cabinet pulls','Serving trays']", "inventory")
exec(src)
def exchange(arm,qty=(2,1),revisions=(1,),cart=None,condition='plain',attribute='color',layout='catalog',tail=6,debug=False):
    a,q,w,goods,qty=prepare(arm,'USD',[19,23,29][:len(qty)],qty,'approval',len(revisions)+1)
    actions=[];answers=[];prompts=[];cart=cart or qty
    def answer(path,body):
        if 'actions' in body:
            assert all(t['name'] in ('detail_product','find_goods','contrast_products','trolley_contents') for t in body['actions'])
            parts=[answer(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(body['actions'])]
            return SimpleNamespace(data=dict(observations=[x['observation'] for x in parts],step=body['step']+len(parts)-1,finished=False,replayed=False))
        assert path=='/environment/call' and 'action' in body
        t=body['action'];actions.append(copy.deepcopy(t))
        obj=w.respond(body)
        if t['name']==q.ask_tool:
            if len(answers)<len(revisions):
                n=revisions[len(answers)]
                value='switch '+goods[n-1]['name']+' to '+updated_value
                if condition=='stale':obj['replayed']=True
            else:
                value=dict(hold='Please wait.',cancel='Cancel my order.',ambiguous='Perhaps.').get(condition,'Yes!')
                if condition=='replay_yes':obj['replayed']=True
                if condition=='conflict':
                    value={'reply':'Yes!','answer':'Please wait.'}
            answers.append(value);obj['observation']=value if isinstance(value,dict) else {'reply':value}
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        prompts.append([kind,digest(prompt)])
        if kind=='gate' and len(prompts)==1:return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    products=[]
    for i,r in enumerate(goods,1):
        r.update({attribute:original_value})
        if layout!='infer':r['category']=r['aisle_name']
        products.append(r)
        if i in revisions:
            extra=dict(r,id='New'+r['id'],**{attribute:original_value if condition=='wrong' else updated_value})
            products.append(extra)
            if condition=='wrong':products.append(dict(extra,id='Alt'+r['id'],**{attribute:updated_value}))
            if condition in ('dearer','cheaper','unseen'):products.append(dict(extra,id='Alt'+r['id'],price=extra['price']+(5 if condition=='dearer' else -5)))
    if layout=='nested':
        for x in products:
            x['facts']=dict(x['facts'],**{attribute:x.pop(attribute)})
    if layout=='mixed':products.append(dict(goods[0],id='Side4',category='Protein powder',aisle_name='Protein powder',facts={'protein':'5 g'}))
    w.case['products']=products;w.by_id={r['id']:r for r in products}
    with patch.object(a,'_env',SimpleNamespace(post_verbose=answer)),patch.object(a._PACE,'wait',lambda:None):
        for r in products:
            if condition=='unseen' and r['id'].startswith('Alt'):continue
            z=q.act(q.roles['open'],{'chosen_item_id':r['id']})
            q.rows.setdefault(r['id'],{}).update(z['observation'])
        def edit(i,n,verb='plus'):
            q.act(q.cart_tool,dict(article=i,count_needed=n,verb_type=verb))
        for r,n in zip(goods,qty):edit(r['id'],n)
        q.act(q.roles['cart_view'],{})
        initial=q.basket_ok()
        snapshots=[]
        for i in revisions:
            q.gate_stage='order'
            q.act(q.ask_tool,q.message_args('May I place this order?'))
            q.gate_stage=''
            snapshots.append([list(q.revised_fields),sorted(q.replaced),bool(q.consent),q.version])
        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):
            if n==c and i not in revisions:continue
            edit(r['id'],n,'discard')
            if c:edit(('New' if i in revisions and condition!='original' else '')+r['id'],c)
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart),(q.cart_lines,w.cart)
        key=next(iter(q.cart_lines))
        if condition=='unknown':q.unclear=True
        if condition=='stock':q.rows[key]['stock_ok']=False
        if condition=='fee':q.charges=999
        if condition=='over':q.budget=q.cart_total()-1
        if condition=='currency':q.money='EUR'
        if condition=='numeric':
            q.stock_key='units_in_stock'
            for i,n in q.cart_lines.items():q.rows[i]['units_in_stock']=n-1
        if condition=='negative':q.named_rows[key]=(q.rows[key]['aisle_name'].lower(),'rounded')
        if condition=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
        if condition=='no_contact':q.no_contact=True
        if condition=='no_budget':q.msg_limit=q.msg_used
        q.max_steps=q.step+tail
        ready=q.basket_ok()
        current=q.order_key()
        cut=len(actions);gate=q.gate('order')
        if condition=='moved':q.rows[key]['price']+=3
        if condition=='later_stock':q.rows[key]['stock_ok']=False
        if condition=='later_fee':q.charges=9
        if condition=='later_option':q.options[key]=[('size','Large')]
        due=q.gate_due('order');approved=q.consent==q.order_key() and bool(q.consent)
        if not q.finished:q.act(q.buy_tool,{})
        stop=dict(steps=q.step,messages=w.messages,reason=q.block_reason,ordered=w.finish=='order')
        if not w.finish and not q.broke and q.left()>0:q.finish()
        return dict(stop=stop,initial=initial,revised=snapshots,entered=len(q.revised_fields),cart=dict(w.cart),ready=ready,owners=[q.basket_owners(i) for i in w.cart],
            total=q.cart_total(),key=digest(current),gate=bool(gate),due=due,approved=approved,order=w.finish=='order',terminal=w.finish,
            reason=q.block_reason,steps=q.step,messages=w.messages,replies=answers,cut=cut,prefix=actions[:cut] if debug else digest(actions[:cut]),wire=actions[cut:],prompts=prompts)

samples=[
    (['Running shoes','Travel mugs','Wall hooks'],'size','regular','wide'),
    (['Tea towels','Pencil cases','Napkins'],'material','linen','cotton'),
    (['Floor lamps','Coffee tables','Photo frames'],'finish','matte','glossy'),
    (['Tablet covers','Cooking pots','Face masks'],'colour','black','violet'),
    (['Adapters','Desk lights','Coffee mills'],'voltage','low','high'),
    (['Pasta','Fruit bars','Nut butter'],'flavour','plain','spicy')]
rows={}
for (inventory,attribute,original_value,updated_value),layout,qty,revision in itertools.product(samples,('catalog','nested','infer'),((3,),(3,1),(3,1,2)),(1,2)):
    if revision>len(qty):continue
    for cart,cond in [(qty,'plain'),(tuple(reversed(qty)),'plain'),(qty,'wrong'),(qty,'numeric')]:
        tag='/'.join(map(str,(inventory[0],attribute,layout,qty,revision,cart,cond)))
        if tag in rows:continue
        obs={arm:exchange(arm,qty=qty,revisions=(revision,),cart=cart,attribute=attribute,condition=cond,layout=layout) for arm in ('base','D')}
        b,x=obs.values()
        assert b['prefix']==x['prefix'] and (not x['order'] or x==b)
        if b['order'] and cart==qty:assert b==x
        if x!=b:assert cart!=qty and b['entered'] and not x['order']
        assert not x['order'] or cond!='numeric'
        rows[tag]=dict(revision_seen=bool(x['entered']),right_units=cart==qty,base=b,delta=x if b!=x else {})
stats=Counter()
for tag,r in rows.items():
    b=r['base'];x=r['delta'] or b
    stats.update(n=1,recognized=r['revision_seen'],changed=bool(r['delta']),prevented=b['order'] and not x['order'],remaining=x['order'] and not r['right_units'],
        missed_change=x['order'] and tag.endswith('/wrong'),untracked=not r['revision_seen'] and x['order'],new_order=x['order'] and not b['order'])
print(stats)
keep('alternate',dict(pins=[profile(k) for k in ('base','D')],rows=rows,stats=stats))
ALTERNATE
run35 <<'SCHEMA'
exec(block('ALTERNATE','v35-plan').split('samples=')[0])
arms='base W G WG D DW DG DWG'.split()
metrics=defaultdict(Counter)
refs=given('alternate')['rows']
samples=[
    (['Running shoes','Travel mugs','Wall hooks'],'size','regular','wide'),
    (['Tea towels','Pencil cases','Napkins'],'material','linen','cotton'),
    (['Floor lamps','Coffee tables','Photo frames'],'finish','matte','glossy'),
    (['Tablet covers','Cooking pots','Face masks'],'colour','black','violet'),
    (['Adapters','Desk lights','Coffee mills'],'voltage','low','high'),
    (['Pasta','Fruit bars','Nut butter'],'flavour','plain','spicy')]
rows={}
for (inventory,attribute,original_value,updated_value),layout,qty,revision in itertools.product(samples,('catalog','nested','infer'),((3,),(3,1),(3,1,2)),(1,2)):
    if revision>len(qty):continue
    for cart,cond in [(qty,'plain'),(tuple(reversed(qty)),'plain'),(qty,'wrong'),(qty,'numeric')]:
        tag='/'.join(map(str,(inventory[0],attribute,layout,qty,revision,cart,cond)))
        if tag in rows:continue
        obs={arm:exchange(arm,qty=qty,revisions=(revision,),cart=cart,attribute=attribute,condition=cond,layout=layout) for arm in arms}
        b=obs['base']
        ref=refs[tag]
        assert norm35(b)==ref['base'] and norm35(obs['D'])==(ref['delta'] or ref['base']),tag
        valid=cart==qty and cond=='plain'
        for arm,x in obs.items():
            assert x['prefix']==b['prefix']
            metrics[arm].update(n=1,recognized=bool(x['entered']),valid=x['order'] and valid,wrong=x['order'] and not valid,
                lost=b['order'] and valid and not x['order'],prevented=b['order'] and not valid and not x['order'],
                new=x['order'] and not b['order'],new_risk=x['order'] and not b['order'] and not valid,
                lost_end=bool(b['terminal'] and not x['terminal']))
        rows[tag]={arm:x for arm,x in obs.items() if x!=b}
keep('schema',dict(pins={x:profile(x) for x in arms},stats=metrics,changes=rows))
for k,x in metrics.items():print(k,*[x[i] for i in ('valid','wrong','lost','prevented','new','new_risk','lost_end')])
SCHEMA
run35 <<'SCHEDULE'
import random
exec(block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0])
refs=given('alternate')['rows']
jobs={}
for (inventory,attribute,original_value,updated_value),layout,qty,revision in itertools.product(samples,('catalog','nested','infer'),((3,),(3,1),(3,1,2)),(1,2)):
    if revision>len(qty):continue
    for cart,cond in [(qty,'plain'),(tuple(reversed(qty)),'plain'),(qty,'wrong'),(qty,'numeric')]:
        tag='/'.join(map(str,(inventory[0],attribute,layout,qty,revision,cart,cond)))
        if tag in jobs:continue
        jobs[tag]=(inventory,original_value,updated_value,dict(qty=qty,revisions=(revision,),cart=cart,attribute=attribute,condition=cond,layout=layout))
assert jobs.keys()==refs.keys() and len(jobs)==342
batches=[[k for k in jobs if k.split('/')[0]==sample[0][0]] for sample in samples]
assert all(len(row)==57 for row in batches)
interleaved=[k for batch in zip(*batches) for k in batch]
shuffled=list(jobs)
random.Random(35071).shuffle(shuffled)
order={'isolated':list(jobs),'interleaved':interleaved,'shuffled':shuffled}
evidence={}
for schedule,sequence in order.items():
    agent.cache_clear()
    observed=defaultdict(list)
    for n,key in enumerate(sequence):
        if schedule=='isolated' and n%57==0:agent.cache_clear()
        inventory,original_value,updated_value,params=jobs[key]
        for arm in ('base','D'):
            row=norm35(exchange(arm,**params))
            wanted=refs[key]['base'] if arm=='base' else (refs[key]['delta'] or refs[key]['base'])
            assert row==wanted,(schedule,arm,key)
            observed[arm].append(digest(row))
    evidence[schedule]=dict(sequence=sequence,rows=observed)
    print(schedule,len(sequence))
keep('schedules',dict(pins=[profile(k) for k in ('base','D')],schedules=evidence))
SCHEDULE
```

## Check the rejected annotated copy and scan the exact candidate

J names the first attempted D file with a comment. The shared gate must reject it. Only the ephemeral path is removed from the stored reports. The AST comparison does not replace rerunning the checks on D.

```bash
run35 <<'EXCLUDED'
import controls29 as c
try:c.run('J','scan',paid)
except AssertionError:pass
else:raise AssertionError('The explanatory comment was unexpectedly allowed')
r=json.loads((v.LAB/'J-gate.json').read_text())
assert not r['ok'] and r['artifact_sha256']==profile('J')['sha256'] and r['explanatory_text']==['comment (line 11471)']
r.pop('artifact')
keep('excluded',r)
import ast
assert ast.dump(ast.parse(variant('J')))==ast.dump(ast.parse(variant('D')))
print(profile('D'))
EXCLUDED
run35 D <<'SCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('scan',report)
print(arm,report['compared'])
SCAN
```

## Replay existing row readers and earlier comparison jobs

The group probe refers to the seven v34 build families. The older group fresh retains its original reader. Custom uses the additional eight v34 planning families. An error in any worker stops this block. Only compare results for exactly the selected hash.

```bash
alljobs=$(run35 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('INDEPENDENT','v33-build'))
def setup34(kind):
    group,job=kind.split(':')
    if group=='planned':read=custom(job)
    elif group=='novel':read=additional(job)
    else:read,_=setup33(kind)
    return read,previous_digest(kind.replace(':','-'))
exec(block('CUSTOM','v34-plan').split('\nkind,*labels=')[0])
kind,arm=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/arm/key
v.LAB.mkdir(exist_ok=True,parents=True)
if kind.startswith("probe:"):
    tag="PRODUCT" if kind.split(":")[1] in ("short","catches") else "FRESH"
    exec(block(tag,"v34-build").split("\nexec(block('COMPARE'")[0].split("\nstage,name=sys.argv")[0])
    reader=independent(kind.split(":")[1])
    ref=physical34("fresh-"+kind.split(":")[1])["source"]
    expected=ref["digest"]
    count=ref["totals"]["n"]
elif kind.startswith('custom:'):
    reader=experiment(kind.split(':')[1])
    ref=report(key)['QI']
    expected=ref['digest']
    count=ref['totals']['n']
else:
    reader,control=setup34(kind)
    ref=report('verified')['records'][key]
    assert control==ref['control']
    expected=ref['selected']
    count=ref['n']
after=json.loads(json.dumps(reader(arm),default=sorted))
summary=dict(n=len(after),digest=digest(after),expected=expected,**profile(arm))
if digest(after)!=expected:
    before=json.loads(json.dumps(reader('base'),default=sorted))
    assert digest(before)==expected
    summary.update(s.compare(before,after))
    summary['before']={i:before[i] for i in summary['changes']}
save(arm+'-rows-'+key,summary)
assert digest(after)==expected and len(after)==count,key
READER
)
run_panel35() {
    run35 "$1" "$label" <<<"$reader"
}
export -f run35 run_panel35
export common reader
label=D
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel35 "$1"' _

oldjobs=$(run35 <<'OLDER'
for job in report('chosen-legacy'):print(job)
OLDER
)
oldreader=$(cat <<'RETAINED'
import matrix29 as m
job=sys.argv[1]
v.LAB=v.LAB/('old-'+job)
v.LAB.mkdir(exist_ok=True,parents=True)
arm=sys.argv[2]
pin=profile(arm)['sha256']
m.ARM,m.PIN=arm,pin
prior=report('chosen-legacy')[job]
def substitute(r,original_hash=report('verified')['candidate']['sha256']):
    if isinstance(r,list):return [substitute(x) for x in r]
    if isinstance(r,dict):
        a={substitute(k):substitute(v) for k,v in r.items()}
        if a.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in a:a[k]=profile(arm)[k]
        return a
    if r in (v.PIN,original_hash):return pin
    return arm if r=='QI' else r
m.read=lambda k:dict(jobs={job:dict(prior,sha256=v.PIN)})
found=m.one(job,paid)
def compare_retained(job,prior,found):
    expected=substitute(prior)
    if 'matches_trial' in expected:del expected['matches_trial']
    if 'result_sha256' in expected:
        if expected['identical']:
            old=out(job[5:],'v22-plan')
            def swap(x):
                if isinstance(x,list):return [swap(t) for t in x]
                if isinstance(x,dict):
                    a={swap(k):swap(t) for k,t in x.items()}
                    if x.get('sha256')==expected['control']:
                        for k in ('bytes','usable'):
                            if k in a:a[k]=profile(arm)[k]
                    return a
                return arm if x=='OTPRADLHVY' else pin if x==expected['control'] else x
            expected['result_sha256']=digest(swap(old))
        else:expected['result_sha256']=digest(expected['trial'])
    assert found==expected,(job,{k for k in expected.keys()|found.keys() if expected.get(k)!=found.get(k)})
save('legacy-'+job,found)
compare_retained(job,prior,found)
RETAINED
)
run_inherited35() {
    run35 "$1" D <<<"$oldreader"
}
export -f run35 run_inherited35
export common oldreader
printf '%s\n' "$oldjobs" | xargs -P 4 -n 1 bash -c 'run_inherited35 "$1"' _
```

## Trace costs, historical actions, static call references and Race 58 controls

```bash
control=$(cat <<'CONTROLS'
kind,arm=sys.argv[1:3]
sys.argv[1:]=[kind]
pin=profile(arm)['sha256']
v.LAB=v.LAB/('final-'+kind)
v.LAB.mkdir(exist_ok=True,parents=True)
section,op=sys.argv[1].split(':')
sys.argv[1:]=[op]
if section=='audit':
    if op in ('timing','cost','index'):
        name=sys.argv[1]
        if name=='cost':
            import study29 as s,study28 as lib
            t=lib.t.a
            shop=lib.api['Shop']
            run=shop.run
            def meter(w):
                result=run(w)
                events.append({k:result[k] for k in ('usd','requests','blocked','phases','finished','wire')})
                events[-1]['messages']=len(w.questions)
                return result
            variants={'review':dict(reply='Yes!',response='Please do not place this order yet.'),'pause':dict(reply='Yes!',value='Please wait until I have reviewed the total.'),
                      'clean':dict(reply='Yes!'),'ordinary_hold':dict(reply='Yes!',answer='Please wait for my confirmation.')}
            results={}
            with patch.object(shop,'run',meter),patch.dict(t.REPLIES,variants):
                for label in ('base',arm):
                    a=lib.api['load'](v.write(label))
                    events=[]
                    rows={}
                    for prompt in ('asked','quoted','rewrite'):
                        for tag in variants:
                            for n in (3,4,8):
                                t.one(a,prompt,tag,n)
                                rows[f'{prompt}/{tag}/{n}']=events[-1]
                    assert len(events)==36
                    results[label]=dict(**v.c.info(variant(label)),rows=rows)
            assert results['base']['rows']==results[arm]['rows']
        elif name=='index':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            import retained29,anatomy28 as anatomy
            import anatomy as original
            index=original.indexer.index
            def complete(text):
                extra='revised_fields replaced removed exact_qty stale_order price_key key_memo rows_rev exit_forbidden cart_lines charges consent denied_key field_guard field_review plain_prefix checkout_step direct_edit early_terms early_clock unknown_terms hold_exit stale_order pending_key pending_lines confirming_key named_terms named_rows waiting_field'.split()
                methods='amend withdrawn basket_owners line_owners owns open_order key_table rows_to_open value_search category_key better_key home_label value_template pages_ahead fill_facts buyable item_counts price_cap stopped cart_total basket_price row_verdict field_halt field_answer field_details field_conflict field_terms order_question message_evidence gate_due basket_ok charge_conflict grants direct_order current_warning prior_reply simple_view simple_tools required_payment_exit payment_warning order_key basket_key payment_recorded blocked due check_duties direct_result stopped finish bare_finish decline_now basket_ready'.split()
                with patch.multiple(original.indexer,FIELDS=sorted(set(original.indexer.FIELDS)|set(extra)),METHODS=sorted(set(original.indexer.METHODS)|set(methods))):
                    return index(text)
            with patch.object(original.indexer,'index',complete):results=retained29.run('anatomy',paid)
            print(results['introduced_state'])
        elif name=='timing':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            f=p.parent/'v12-plan/timing.py'
            source=f.read_text().replace('v11','v34').replace('from anatomy12','from matrix29')
            ns=dict(__file__=str(f),__name__='timing')
            exec(compile(source,'timing.py','exec'),ns)
            results=ns['run']()
            print(results['medians'])
        save('final-audit-'+name,results)

    else:
        from collections import Counter
        import matrix29 as m
        m.ARM,m.PIN=arm,pin
        import retained29 as retained
        name=sys.argv[1]
        if name in ('accepted','coverage','paths','anatomy','carts','prefix'):
            data=retained.run(name,paid)
        elif name=='recovery':
            import recovery29
            data=recovery29.run()
        elif name.startswith('contract-'):
            import contract28 as z
            with patch.object(z,'v',v):data=z.run(['F','C',arm],name.split('-')[1])
        elif name in ('owners','slots','approval','reserve'):
            sys.path.insert(0,str(p.parent/'v27-plan'))
            import dispatch27 as d
            prior=out('paid27','v27-plan')['tasks']
            agents={k:d.h.load(v.write(k)) for k in ('base',*({'owners':['Y'],'approval':['N','P','MR']}.get(name,[])),arm)}
            data={'hashes':{k:a.source_digest for k,a in agents.items()},'tasks':{}}
            for c,r,a,g in d.h.panel():
                key=c['task']
                t=prior[key]
                ready=t['group']=='decline_fit_ready'
                missing=t['group']=='decline_fit_approval_missing'
                row=dict(group=t['group'],change=g['change'])
                if name=='owners':
                    if len(c['lines'])<2 or not r['cart']:continue
                    for k,agent in agents.items():
                        q,w=d.seed(agent,c)
                        with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]=dict(column=q.category_key(),owners={i:q.basket_owners(i) for i in q.cart_lines},
                            labels={i:{f:x for f,x in q.rows[i].items() if f in ('brand','aisle_name','category','shelf')} for i in q.cart_lines},
                            **{f:obs[f] for f in ('ok','matched','order','verdict','reason','due','messages')})
                elif name=='slots':
                    if not missing:continue
                    last=t['asks'][-1]['i']
                    row.update(slots=3-len(t['asks']),last=t['contacts'][-1],last_at=last,last_edit=t['edits'][-1]['i'])
                    for k,agent in agents.items():
                        row[k]={}
                        for turn,cut in [('exit',len(a)),('last_contact',last)]:
                            state=d.drive(agent,c,a[:cut-1],tail='stop')
                            assert state['matched']
                            b=row[k][turn]=dict(ready=state['ok'],due=state['due'],used=state['messages'])
                            if state['ok'] and state['due'] and state['messages']<3:
                                b['branch']=d.drive(agent,c,a[:cut],tail='gate',proposal='May I place this order?')
                elif name=='approval':
                    if not t['approval'] or not t['consent']:continue
                    pos=next(x for x in t['asks'][::-1] if x['grant'])
                    row.update(at=pos['i'],original=pos['phrase'],asked=pos['order'])
                    for k,agent in agents.items():
                        row[k]={}
                        for label,text in [('proposed',pos['phrase']),('plain','May I place this order?'),('append',pos['phrase']+' May I place this order?')]:
                            obs=d.drive(agent,c,a[:pos['i']],tail='gate',proposal=text)
                            row[k][label]={f:obs[f] for f in ('ok','matched','order','verdict','approved','commands','messages','requests','reason')}
                else:
                    if not (ready or missing):continue
                    for k,agent in agents.items():
                        obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]={f:obs[f] for f in ('ok','matched','order','verdict','approved','due','messages','requests','reason')}
                assert row['base']==row[arm],key
                data['tasks'][key]=row
        else:raise ValueError(name)
        save('final-audit-'+name,data)
        print(name,'OK')

elif section=='check':
    import controls29 as c
    from contextlib import redirect_stdout
    from io import StringIO
    from subprocess import check_output
    op=sys.argv[1]
    v.write(arm)
    if op=='static':
        buf=check_output([sys.executable,'-IB',str(p.parent/'v1-build/originality.py'),str(v.write(arm)),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']).decode()
        sys.stdin=StringIO(buf)
    with redirect_stdout(StringIO()) as capture:
        c.run(arm,op,paid)
    if op in ('history','static'):result=json.loads(capture.getvalue())
    elif op=='scan':result=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
    else:result=json.loads((v.LAB/arm/'source/source'/(op+'.json')).read_bytes())
    save('final-check-'+op,result)
    print(op,'OK')

elif section=='diagnosis':
    save0=save
    def save(k,r):save0('final-'+k,r)
    exec(body(4).replace("('base','J','VFGM','VFGMJ')","('base',arm)"))
CONTROLS
)
run_control35() {
    run35 "$1" D <<<"$control"
}
export -f run35 run_control35
export common control
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history,limits} | xargs -P 3 -n 1 bash -c 'run_control35 "$1"' _

run_control35 audit:timing
run35 <<'RACE'
given=past
def race_block(k):return block(k,'v34-race58')
exec(race_block('IMPORTS'))
arm='D'
v.LAB=v.LAB/'race'
results={}
for name in 'contacts units evidence authority temporal binding approval fresh pressure'.split():
    data=past('verified-'+name)
    exec(race_block('STRESS' if name=='pressure' else 'BOUND'))
    exec(race_block('PRESSURE') if name=='pressure' else race_block('CASES')+'\n'+race_block('MORE'))
    inputs=dict(cases(name))
    assert norm35(inputs)==data['inputs']
    actual_rows={i:norm35(route(arm,**params)) for i,params in inputs.items()}
    assert actual_rows==data['arms']['base']['rows'] and not any(x['soft'] for x in actual_rows.values()),name
    results[name]=dict(n=len(actual_rows),digest=digest(actual_rows))
assert sum(x['n'] for x in results.values())==639
raw=block('CROSSED','v34-build')
physical={arm:v.write(arm)}
exec(raw[raw.index("src=block('STRESS'"):raw.index("before=cross('base')")])
crossed=cross(arm)
assert len(crossed)==216 and digest(crossed)==physical34('crossed')['source']
results['crossed']=dict(n=len(crossed),digest=digest(crossed))
keep('race',dict(pin=profile(arm),groups=results))
print(results.keys())
RACE
run35 <<'COLLECT'
def readlab(name):return json.loads((bundle_parts/(name+'.json')).read_bytes())
prior=report('verified')
keys=sorted(list(prior['records'])+list(prior['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()])
keep('retained',{k:readlab('D-rows-'+k) for k in keys})
keep('legacy',{k:readlab('legacy-'+k) for k in report('chosen-legacy')})
for key in 'audit-index audit-cost audit-coverage audit-accepted audit-carts audit-paths audit-timing check-history check-limits check-trace'.split():
    keep(key,readlab('final-'+key))
print(len(keys),sum(x['n'] for x in given('retained').values()),len(given('legacy')))
COLLECT
```

## Verify all conditions before writing the regenerated evidence index

```bash
run35 <<'SEAL'
exec(block('VERIFY','v35-plan').split('\nfound=verify()')[0])
found=verify()
keep('verified',found)
print('checked',found['candidate'],len(found['files']),found['peers'])
SEAL
```
