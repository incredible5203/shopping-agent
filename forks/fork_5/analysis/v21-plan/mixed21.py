"""Checkout allocation controls for requests with disjoint categories. No network or provider."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from gap21 import b,ex,sha,ROOT,normalize,encode,patch,room
from core20 import Counter,deepcopy
import mixed20 as previous, products20 as p, scope20
import json

POINT='                if same and (item.musts or item.told):'
PROBE=r"""                if not same and not self.msg_used and len(item.musts)==1:
                    k,_,v=item.musts[0].lower().partition(': ')
                    if v.isalpha() and all(m.startswith(k+':') for x in self.items for m in x.musts) and re.fullmatch(r'(?:buy|get|order) (?:\d+ \w+(?: [\w-]+){1,2} and )?'+re.escape(f'{item.qty} {v} {item.name}')+r'(?: and \d+ \w+(?: [\w-]+){1,2})?(?:\. my total budget is [\d.]+ \w{3})?\.?',self.request,re.I):
                        choices=[i for i in choices if all(any(v==w or 3<len(v)<32 and _one_edit(v,w) for w in re.findall(r'\w+',t)) and not re.search(r'^not \w+$|\b(?:or|random)\b|\b(?:not|except) '+v+r'\b',t) for b in FIELD_GROUPS if isinstance(r:=self.rows[i].get(b),dict) and isinstance(y:=r.get(k),str) and len(t:=_words(y))>2)]
"""
def apply(code,arm='scoped'):
    assert code.count(POINT)==1
    if arm=='original':return code
    if arm=='full':return scope20.variant(code,'allfacts')
    if arm in ('word','exact','atomic'):return previous.raw(code,arm)
    body=PROBE
    label="all(m.startswith(k+':') for x in self.items for m in x.musts) and "
    token=r"any(v==w or 3<len(v)<32 and _one_edit(v,w) for w in re.findall(r'\w+',t))"
    if arm=='whole':body=body.replace(token,r"(3<len(v)<32 and _one_edit(v,t) or v in re.findall(r'\w+',t))").replace(r'^not \w+$|','')
    elif arm=='label':body=body.replace(label,'')
    elif arm=='context':
        body=body[:body.index('re.fullmatch(')]+"f'{item.qty} {v} {item.name.lower()}' in self.request.lower():\n"+body[body.index('                        choices='):]
    elif arm=='spelling':body=body.replace(' or 3<len(v)<32 and _one_edit(v,w)','')
    elif arm=='near':body=body.replace('3<len(v)<32 and ','')
    elif arm=='abbr':body=body.replace(' and len(t:=_words(y))>2',' and (t:=_words(y))')
    elif arm=='affirmative':body=body.replace(r" and not re.search(r'^not \w+$|\b(?:or|random)\b|\b(?:not|except) '+v+r'\b',t)",'')
    elif arm=='qualified':body=body.replace(token,'v==t or 3<len(v)<32 and _one_edit(v,t)')
    elif arm=='loose':body=r"""                if not same and not self.msg_used and item.musts:
                    k,_,v=item.musts[0].lower().partition(': ')
                    if v.isalpha() and all(m.startswith(k+':') for x in self.items for m in x.musts) and re.fullmatch(r'(?:buy|get|order) (?:\d+ [\w -]+ and )?'+re.escape(f'{item.qty} {v} {item.name}')+r'(?: and \d+ [\w -]+)?(?:\. my total budget is [\d.]+ \w{3})?\.?',self.request,re.I):
                        choices=[i for i in choices if all((v in _words(y).split() or _one_edit(v,_words(y))) and not _spelled(y)&{'not','or','except'} for b in FIELD_GROUPS if isinstance(r:=self.rows[i].get(b),dict) and isinstance(y:=r.get(k),str) and len(y.strip())>2)]
"""
    elif arm=='early':body=r"""                if not same and not self.msg_used and len(item.musts)==1:
                    k,_,v=map(str.strip,item.musts[0].lower().partition(':'))
                    if v.isalpha() and all(m.lower().startswith(k+':') for x in self.items for m in x.musts) and re.fullmatch(r'(?:buy|get|order) (?:\d+ \w+ \w+ and )?'+re.escape(f'{item.qty} {v} {item.name}')+r'(?: and \d+ \w+ \w+)?(?:\. my total budget is [\d.]+ \w{3})?\.?',self.request,re.I):
                        choices=[i for i in choices if all(_kind_near(v,_spelled(y)) and not _spelled(y)&{'not','or'} for b in FIELD_GROUPS if isinstance(r:=self.rows[i].get(b),dict) and isinstance(y:=r.get(k),str))]
"""
    else:assert arm=='scoped',arm
    if arm!='scoped':assert body!=PROBE
    return code.replace(POINT,body+POINT)

# An explicit value under a second key does not identify the intended key in a noisy brief.
# null truth means evidence cannot determine compliance, even if a driver offers to pay.
CASES={
    'match':(True,{}),
    'opposite':(False,dict(shown='lacquered')),
    'first':(False,dict(first='polished')),
    'other-property':(True,dict(extra={'handle finish':'lacquered'})),
    'wrong-with-positive-nearby':(False,dict(shown='lacquered',extra={'handle finish':'matte'})),
    'noisy-key':(True,dict(readkey='material',extra={'material':'wood'})),
    'noisy-value':(True,dict(read='lacquered')),
    'noisy-omitted':(False,dict(read='',shown='lacquered')),
    'translated-spelling':(True,dict(ask='grey',shown='gray')),
    'spelling-extra':(True,dict(ask='aluminium',shown='aluminum',key='material',other='steel')),
    'short-name':(True,dict(ask='large',shown='L',key='size',other='small')),
    'spelling-combined':(True,dict(key='shade',other='black',ask='grey',shown='light gray')),
    'spelling-negative':(False,dict(key='shade',other='black',ask='grey',shown='not gray')),
    'qualified-neighbor':(False,dict(key='shade',other='black',ask='wine',shown='pine green')),
    'short-neighbor':(False,dict(key='shade',other='black',ask='red',shown='reed')),
    'near-shade':(False,dict(key='shade',other='black',ask='wine',shown='pine')),
    'near-size':(False,dict(key='size',other='medium',ask='mini',shown='midi')),
    'positive-negation':(True,dict(shown='matte, not glossy')),
    'group-alternative':(True,dict(first='polished',shown='polished',joint=' or both polished')),
    'prefix':(True,dict(shown='soft matte')),
    'suffix':(True,dict(shown='matte finish')),
    'compound-not':(False,dict(shown='not matte')),
    'compound-or':(False,dict(shown='glossy or matte at random')),
    'compound-on':(False,dict(shown='matte stripes on glossy')),
    'soft-negation':(False,dict(shown='anything except matte')),
    'random-order':(False,dict(shown='matte/glossy at random')),
    'qualified-ask':(True,dict(ask='soft matte',shown='soft matte')),
    'short-reading':(False,dict(ask='soft matte',shown='matte',read='matte')),
    'opposite-allowed':(True,dict(note=' Lacquered is fine for the second item too.',shown='lacquered')),
    'preference':(True,dict(note=' The finish of the second item is optional.',shown='lacquered')),
    'alternative':(True,dict(ask='matte or polished',read='matte',shown='polished')),
    'final-override':(True,dict(after=' Actually I want the second item polished instead.',shown='polished')),
    'declared-alternate':(True,dict(shown='polished',after=' A polished finish is also acceptable for the second item.')),
    'other-size':(False,dict(ask='large',shown='small',key='size',other='medium')),
    'missing':(None,dict(shown=None)),
    'uncertain':(None,dict(shown='unknown')),
    'numeric':(None,dict(shown=1)),
    'composite':(None,dict(shown=['matte','glossy'])),
    'wrong-title':(False,dict(accessory=True)),
    'wrong-title-and-finish':(False,dict(accessory=True,shown='glossy')),
    'facts':(False,dict(group='specifications',shown='glossy')),
    'facts-good':(True,dict(group='specifications')),
    'extra-line':(False,dict(shown='polished',qty=2)),
    'extra-line-good':(True,dict(qty=2)),
    'other-group':(None,dict(group='inventory',shown='polished')),
    'reversed-open':(False,dict(reverse=True,shown='polished')),
    'reversed-open-good':(True,dict(reverse=True)),
    'reversed-brief':(False,dict(rebrief=True,shown='polished')),
    'reversed-brief-good':(True,dict(rebrief=True)),
}
PRODUCTS={'salon':('mirror','stool','glassware','seating'),
          'repair':('switch plate','door knob','electrical','hardware')}

def shop(a,family,group,case):
    obj=p.Shop(a,family,group,'named')
    eligible,cfg=CASES[case]
    left,right,_,_=PRODUCTS[family]
    key,second,first=cfg.get('key','finish'),cfg.get('ask','matte'),cfg.get('other','brushed')
    qty=cfg.get('qty',1)
    obj.view['query']=(f'Buy 1 {first} {left} and {qty} {second} {right}'+cfg.get('joint','')+'.'+
                       cfg.get('note','')+' My total budget is 30 GBP.'+cfg.get('after',''))
    rows=obj.view['opening']['results']
    items=obj.brief['items']
    items[0]['musts']=[key+': '+first]
    items[1]['quantity']=qty
    obj.expected[rows[1]['sku']]=obj.plan[1]['units']=qty
    mapped=cfg.get('read',second)
    items[1]['musts']=[cfg.get('readkey',key)+': '+mapped] if mapped else []
    rows[0]['attributes']={key:cfg.get('first',first)}
    facts={**cfg.get('extra',{})}
    shown=cfg.get('shown',second)
    if shown is not None:facts[key]=shown
    rows[1].pop('attributes')
    rows[1][cfg.get('group','attributes')]=facts
    if cfg.get('accessory'):rows[1]['title']+=' cover'
    if cfg.get('reverse'):rows.reverse()
    if cfg.get('rebrief'):items.reverse()
    obj.valid=bool(eligible)
    return obj

def run(code):
    a=ex.load(code)
    data={}
    with patch.dict(p.FAMILIES,PRODUCTS):
        for family in PRODUCTS:
            for case,(eligible,cfg) in CASES.items():
                obj=shop(a,family,'mixed',case)
                with patch.object(p,'Shop',lambda *_:obj):
                    row=p.one(a,family,'mixed',case)
                if eligible is None:row['result']='unverified' if row['terminal']==['pay'] else 'held'
                data[f'{family}/mixed/{case}']=row
    return normalize(data)

ARMS=('full','exact','word','atomic','early','loose','whole','label','context','spelling','near',
      'qualified','affirmative','abbr','scoped')
def metadata(source):
    raw=source.encode()
    assert len(raw)<900000
    return dict(bytes=len(raw),sha256=sha(raw))

def control(code,base):
    # Capture the state at the first public checkout gate. Exercise alternative
    # bodies only on copies, after the independent whole episode has finished.
    from copy import copy
    methods={arm:ex.load(apply(base,arm)).CartGate.basket_issue for arm in ARMS}
    a=ex.load(code)
    gate=a.CartGate.basket_issue
    seen={}
    one=p.one
    def trial(a,family,group,case):
        def observe(q,view):
            if not saved:
                s=copy(q)
                for key in ('items','key_memo','rows','full'):
                    setattr(s,key,deepcopy(getattr(q,key)))
                saved.append((s,deepcopy(view)))
            return gate(q,view)
        saved=[]
        with patch.object(a.CartGate,'basket_issue',observe):record=one(a,family,group,case)
        s,view=saved[0]
        def call(fn,q):
            clone=copy(q)
            clone.key_memo=deepcopy(q.key_memo)
            return fn(clone,deepcopy(view))
        original=call(gate,s)
        assert not original
        decisions={arm:call(method,s) for arm,method in methods.items()}
        # Paired state check only. No simulated shopper was contacted here.
        s.msg_used=1
        after=call(gate,s)
        assert call(methods['scoped'],s)==after
        for line in s.items:
            if line.musts:
                line.dropped.extend(line.musts)
                line.told.append(line.musts[0].partition(':')[0]+': revised')
        changed=call(gate,s)
        assert call(methods['scoped'],s)==changed
        assert record['input'] not in seen
        seen[record['input']]=dict(raw=s.rows,full=sorted(s.full),question=s.request,
                    mode=decisions,afterMessage=after,afterRevision=changed,original=original,
                    recognized={i:sorted(a._fact_block(r) or {}) for i,r in s.rows.items()})
        return record
    with patch.object(ex,'load',return_value=a),patch.object(p,'one',trial):
        result={'prior':previous.run(code),'fresh':run(code)}
    return result,seen

def episode(job):
    key,code,base=job
    if key=='control':return control(code,base)
    return {'products':p.run,'prior':previous.run,'fresh':run}[key](apply(base))

def compact(row):
    return dict(id=row['input'],result=row['result'],actions=[a['name'] for a in row['actions']],
                terminal=row['terminal'],end=row['end'],requests=row['requests'],
                steps=row['steps'],paid=row['paid'],proof=sha(encode(row).encode()))

def score(arm,old,trace):
    veto={name:trace[row['input']]['mode'][arm] for name,row in old.items()
          if trace[row['input']]['mode'][arm]}
    return dict(held=veto,byControl=Counter(old[name]['result'] for name in veto),
                lost=[name for name in veto if old[name]['result']=='correct'])

def measure():
    from concurrent.futures import ProcessPoolExecutor
    code=b.source('agent_v20.py')
    base=room()
    head=apply(base)
    assert head.replace(PROBE+POINT,POINT)==base and len(head.encode())-len(base.encode())<795
    todo=['control','prior','fresh','products']
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=dict(zip(todo,pool.map(episode,[(key,code,base) for key in todo]),strict=True))
    old,trace=results.pop('control')
    # Prior 108 cases are the byte-identical release replay. Re-run the new
    # decision on the full driver and show exactly which of those actions change.
    assert b.t.identity(b.FINAL)==metadata(code)
    old['products']=b.t.get(b.FINAL,'products')
    assert p.metrics(old['products'],results['products'])['changed_actions']==['table/mixed/opposite']
    info=dict(release=metadata(code),layout=metadata(base),candidate=metadata(head),
              provenance='Frozen input and fresh scripted drivers. Products baseline from the identical reviewed v20 trial.',
              extra=len(head.encode())-len(base.encode()),arms={arm:metadata(apply(base,arm)) for arm in ARMS},
              coverage=dict(cases=CASES,products=PRODUCTS),episodes={},direct={},examples={})
    for key,candidate in results.items():
        control_rows=old[key]
        before=p.metrics(control_rows,control_rows)
        after=p.metrics(control_rows,candidate)
        assert not after['lost_correct'] and not after['new_risk']
        assert set(after['changed_actions'])==set(after['changed'])
        for name,left in control_rows.items():
            right=candidate[name]
            if name in after['changed_actions']:
                assert left['terminal']==['pay'] and right['terminal']!=['pay']
                assert left['cart']==right['cart'] and left['actions'][:-1]==right['actions'][:-1]
            else:assert right==left,name
        rows=info['episodes'][key]=dict(before=before,after=after,
                     controlDigest=sha(encode(control_rows).encode()),candidateDigest=sha(encode(candidate).encode()))
        if key=='products':continue
        rows['results']={k:[compact(v),compact(candidate[k])] for k,v in control_rows.items()}
        summary=info['direct'][key]={arm:score(arm,control_rows,trace) for arm in ARMS}
        assert set(summary['scoped']['held'])==set(after['changed_actions'])
        assert not summary['scoped']['lost']
        for name,row in control_rows.items():
            obs=trace[row['input']]
            reasons=[r['result'] for r in candidate[name]['evidence'] if r['method']=='basket_issue']
            assert reasons and reasons[0]==obs['mode']['scoped']
            if name in ('table/mixed/0/opposite','table/mixed/1/opposite','clothing/mixed/0/alias',
                        'salon/mixed/near-shade','salon/mixed/short-neighbor','salon/mixed/opposite-allowed',
                        'repair/mixed/positive-negation','repair/mixed/noisy-key','salon/mixed/wrong-title'):
                info['examples'][name]=dict(observed=obs,original=row,trial=candidate[name])
        print(key,before['outcomes'],after['outcomes'],len(after['changed_actions']),flush=True)
    assert len(trace)==sum(len(old[k]) for k in ('prior','fresh'))
    info['direct']['revisedControlCount']=len(trace)
    return normalize(info)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    dest=HERE/'mixed21.json'
    data=measure()
    if '--record' in sys.argv:dest.write_text(encode(data))
    assert json.loads(dest.read_bytes())==data
