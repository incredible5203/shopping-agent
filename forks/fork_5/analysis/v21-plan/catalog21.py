"""Offline basket assignment when category and metadata coverage change independently."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'v20-plan')]
from core20 import FORK, ex, normalize, sha, Counter, json
import profile20, evolution20, transfer

SHA='7c1d03563733da412fee6e7d46b5b5556751b982de35bcd2534dbeaeaae7bf5e'
ANCHOR='        labels = {i:_words(str(self.rows[i].get(category) or \'\')) for i in bag}'
VETO="""        if len(self.items)==1 and _words(category or '') in ('currency','brand','status','vendor'):
            item = self.items[0]
            axes = {k for r in self.rows.values() for k in r if _words(k) in FIELD_OWNERS}
            if len(axes)==1 and item.shelf and ' from '+_words(item.shelf)+' ' in _words(self.request)+' ':
                k = axes.pop()
                if any(r.get(k)==item.shelf for r in self.rows.values()) and any(
                        self.rows[i].get(k) and not self.owns(item,str(self.rows[i][k])) for i in bag):
                    return 'wrong category'
"""


LIMIT="""        if len(self.items)==1 and _words(category or '') in ('currency','brand','status','vendor'):
            s = self.items[0].shelf
            axes = {k for r in self.rows.values() for k in r if _words(k) in FIELD_OWNERS}
            if len(axes)==1 and s and re.fullmatch(r'(?:buy|order|get) (?:one|two|[0-9]+) from '+re.escape(_words(s)),_words(self.request)):
                k = axes.pop()
                if all(isinstance(self.rows[i].get(k),str) and self.rows[i][k] for i in bag) and any(r.get(k)==s for r in self.rows.values()):
                    category = k
"""


GUARD="""        if len(self.items)==1 and _words(category or '') in ('currency','brand','status','vendor'):
            x=self.items[0]
            a={k for r in self.rows.values() for k in r if _words(k) in FIELD_OWNERS}
            if len(a)==1 and x.shelf and not x.told and re.fullmatch(r'(?:buy|order|get) (?:one|[0-9]+) from '+re.escape(_words(x.shelf)),_words(self.request)):
                k=a.pop()
                if any(r.get(k)==x.shelf for r in self.rows.values()) and any(self.rows[i].get(k) and not self.owns(x,str(self.rows[i][k])) for i in bag):
                    return 'wrong category'
"""


STRICT="""        if len(self.items)==1 and _words(category) in ('currency','brand','status','vendor'):
            x=self.items[0]
            a={k for r in self.rows.values() for k in r if _words(k) in (*FIELD_OWNERS,'product section','item department')}
            if len(a)==1 and x.shelf and not x.told and re.fullmatch(r'(?:buy|order|get) (?:one|[0-9]+) from '+re.escape(_words(x.shelf)),_words(self.request)):
                k=a.pop()
                ys=[r.get(k) for r in self.rows.values()]
                if x.shelf in ys and any(isinstance(v,str) and v and ys.count(v)>1 and not self.owns(x,v) for v in (self.rows[i].get(k) for i in bag)):
                    return 'wrong category'
"""


NONBRAND=STRICT.replace("'currency','brand','status','vendor'","'currency','status','vendor'")
UNCLAIMED=STRICT.replace(" and _words(category) in ('currency','brand','status','vendor')","").replace(
    "for i in bag)", "for i in bag if not any(_words(w)==_words(x.shelf) for w in self.rows[i].values()))")
CONTAINED=UNCLAIMED.replace('_words(w)==_words(x.shelf)','_words(x.shelf) in _words(w)')
KNOWN=CONTAINED.replace('isinstance(v,str) and v and ',"type(v) is str and _words(v) not in ('',*NO_NAME) and ").replace(
    'not any(_words(x.shelf) in _words(w) for w in self.rows[i].values())',
    '_words(x.shelf) not in _words(self.rows[i])')


def apply(code,arm='strict'):
    assert code.count(ANCHOR)==1
    addition = dict(phrase=VETO,local=LIMIT,guard=GUARD,strict=STRICT,nonbrand=NONBRAND,
                    unclaimed=UNCLAIMED,contained=CONTAINED,known=KNOWN)[arm]
    return code.replace(ANCHOR,addition+ANCHOR)


SHELVES = (('Orchids','Vases'),('Brushes','Canvases'))
CONTROLS = ('focus','collision','currency','vendor','status','disjoint','mixed','opaque',
            'dueling','missing','malformed','stale','rich','uniform','repaired','changed','substring','withdrawn',
            'brand-only','shelf-alias','term','typed','no-quote','multi','quantity','wrong-units','late','competing-alias')
PAGES = ((0,1),(2,3),(4,5,6))
OWNERS = (0,0,1,1,0,1,0)
PLACEHOLDERS=('unknown','None','NULL','N/A','   ')


def fixture(agent,labels,mode,reverse,right,signal=None):
    q = transfer.init(agent.Loom,[dict(ref='dummy-783',list_price=7,line_count=1)],unit='EUR')
    q.items=[]
    q.rows.clear()
    q.roles['search']='findGoods'
    q.schemas['findGoods']={'properties':{'brand':dict(type='string',enum=list(labels))}}
    if signal=='vendor':q.schemas['findGoods']['properties']={'vendor':dict(type='string',enum=list(labels))}
    wanted = labels if mode=='multi' else labels[:1]
    units = 2 if mode=='quantity' else 1
    q.request = 'Buy '+('2' if units==2 else 'one')+' from '+' and one from '.join(wanted)+'.'
    if mode=='wrong-units':q.request='Buy 2 from '+labels[0]+'.'
    if mode=='withdrawn':q.request += ' Actually, buy one from '+labels[1]+' instead.'
    if mode=='substring':q.request='Order one from '+labels[0]+'plus.'
    if mode=='no-quote':q.request='Choose the least expensive suitable item.'
    if mode=='term':q.request='Get one from '+labels[0]+' without delay.'
    q.items_of_brief(dict(items=[dict(name=label,shelf=label,quantity=units,musts=[]) for label in wanted]))
    if mode=='late':q.items[0].told.append('Buy '+labels[1]+' instead.')
    def add(i,repair):
        ident=f'YT-{630+i}'
        idx = OWNERS[i]
        if mode=='uniform':idx=0
        if mode=='changed' and i==1 and repair:idx=1
        row=dict(ref=ident,title=f'Workshop edition {803+i}',stock=5,list_price=9+i)
        field='shelf' if mode=='shelf-alias' else 'productCategory' if mode=='typed' else 'zone' if mode=='opaque' else 'category'
        if mode!='missing' and mode!='brand-only' and (i<4 or repair or mode=='rich'):
            row[field]=labels[idx]
        if mode=='dueling':row['aisle']=labels[1-idx]
        if mode=='competing-alias':row['product_section']=labels[1-idx]
        if mode=='malformed' and i==2:row[field]=[labels[1]]
        if mode=='stale' and i==2:row[field]='unknown'
        if mode=='currency':row['currency']='EUR'
        elif mode=='vendor':row['vendor']='South'
        elif mode=='status':row['status']='Available'
        elif mode=='disjoint':row['route']='retail'
        elif mode=='focus':pass
        elif mode=='mixed':row['brand']=labels[(i%2)]
        elif mode=='brand-only':row['brand']=labels[idx]
        else:row['brand']=labels[1-idx]
        if mode!='term':
            row['attributes']={'finish':('rose','white')[idx],'base':('deep','shallow')[idx]}
        if signal is not None:
            assert mode=='currency'
            seller=labels[1-idx]
            if signal=='vendor':
                del row['currency']
                row['vendor']=seller
            elif signal=='sparse-vendor':
                if i in (0,2):row['vendor']=seller.lower()
            elif signal=='nested':row['attributes']['brand']=seller
            elif signal=='title':row['title']=seller+' original '+row['title']
            elif signal=='suffix':row['supplier']=seller+'plus'
            elif signal in PLACEHOLDERS:
                if i in (0,3):row['category']=signal
            else:raise ValueError(signal)
        return dict(reversed(list(row.items()))) if reverse else row
    events=[]
    turns=list(PAGES)
    if mode=='repaired':turns.append((4,5,6))
    if mode=='changed':turns.append((1,))
    for j,page in enumerate(turns):
        q.env.step += 1
        batch=[add(i,j==3) for i in page]
        q.absorb({'results':batch[::-1] if reverse else batch})
        assert q.rows_rev==j+1
        events.append(dict(step=q.rows_rev,group=q.category_key(),checkout=q.category_key(True) if len(q.items)==1 else q.category_key(),
                           pool=[sorted(q.item_ids(n)) for n in range(1,len(q.items)+1)],
                           table=sorted((s,k,n) for s,k,n,_ in q.key_table())))
    if mode=='multi': chosen=[0,2] if right else [0,1]
    elif mode=='uniform':chosen=[0 if right else 1]
    elif mode=='changed':chosen=[0 if right else 1]
    elif mode in ('withdrawn','late'):chosen=[2 if right else 0]
    else:chosen=[0 if right else 2]
    ids=[f'YT-{630+i}' for i in chosen]
    lines=[dict(ref=i,line_count=units,list_price=q.rows[i]['list_price']) for i in ids]
    q.note_cart('addItem',dict(fullPicks=[dict(whichProduct=i,lineQty=units) for i in ids]),
                dict(selection_items=lines,amount_due=sum(r['list_price']*units for r in lines)))
    issue=q.basket_issue(q.order_view())
    dispatch=transfer.pay(q)
    assert not any(e['kind'] in ('crash','soft_crash') for e in q.trace)
    # A missing, conflicting, stale, malformed or ungrounded owner has no positive candidate label.
    uncertain=mode in ('missing','brand-only','dueling','substring','no-quote','opaque','competing-alias') or (
        mode in ('malformed','stale') and not right)
    correct=None if uncertain else bool((right or mode=='uniform') and mode!='wrong-units')
    return dict(events=events,ids=ids,issue=issue,dispatch=dispatch,expected=correct,
                correct=None if uncertain else (dispatch=='dispatch')==correct)


def run(code):
    a=ex.load(code)
    return normalize({'/'.join((labels[0],mode,'reverse' if reverse else 'original','right' if right else 'wrong')):
                      fixture(a,labels,mode,reverse,right)
                      for labels in SHELVES for mode in CONTROLS for reverse in (False,True) for right in (False,True)})


def signals(code):
    a=ex.load(code)
    sample={}
    for pair in SHELVES:
        for signal in ('vendor','sparse-vendor','nested','title','suffix'):
            for reverse in (False,True):
                for right in (False,True):
                    v=fixture(a,pair,'currency',reverse,right,signal)
                    # The request targets the producer in the first four controls. A different
                    # producer with a longer name is incidental to the category in the last one.
                    target=right if signal=='suffix' else not right
                    key='/'.join((pair[0],signal,str(int(reverse)),'class' if right else 'supplier'))
                    sample[key]=dict(v,expected=target,correct=(v['dispatch']=='dispatch')==target)
    return normalize(sample)


def placeholders(code):
    a=ex.load(code)
    sample={}
    for pair in SHELVES:
        for n,blank in enumerate(PLACEHOLDERS):
            for reverse in (False,True):
                for right in (False,True):
                    v=fixture(a,pair,'currency',reverse,right,blank)
                    key='/'.join((pair[0],str(n),str(int(reverse)),'unknown' if right else 'opposite'))
                    # The repeated marker and the single contrary label do not corroborate each other.
                    sample[key]=dict(v,expected=None,correct=None) if right else v
    return normalize(sample)


def expected(key,row):
    return row['expected'] if 'expected' in row else key.split('/')[3]=='right'


def brand_twin(rows):
    # Evaluate an alternative user meaning under exactly the same observations and brief.
    # The brand is swapped on these rows except for the mixed index and brand-only controls.
    selected={}
    for k,v in rows.items():
        mode=k.split('/')[1]
        if mode not in ('collision','mixed','opaque','dueling','missing','malformed','stale','rich',
                        'repaired','changed','brand-only','shelf-alias','typed','quantity','competing-alias'):
            continue
        ident,=v['ids']
        i=int(ident.removeprefix('YT-'))-630
        owner=1 if mode=='changed' and i==1 else OWNERS[i]
        brand=i%2 if mode=='mixed' else owner if mode=='brand-only' else 1-owner
        match=brand==0
        selected[k]=dict(v,expected=match,correct=(v['dispatch']=='dispatch')==match)
    assert len(selected)==120
    return selected


def metrics(rows):
    counts=Counter()
    for key,v in rows.items():
        target=expected(key,v)
        sent=v['dispatch']=='dispatch'
        assert v['correct']==(None if target is None else target==sent)
        counts['n']+=1
        counts['judged']+=target is not None
        counts['correct']+=v['correct'] is True
        counts['false_dispatch']+=target is False and sent
        counts['missed_valid']+=target is True and not sent
        counts['valid_dispatch']+=target is True and sent
        counts['valid_hold']+=target is False and not sent
        counts['unknown']+=target is None
        counts['unknown_dispatch']+=target is None and sent
    assert counts['correct']+counts['false_dispatch']+counts['missed_valid']==counts['judged']
    return dict(counts)


def digest(rows):
    return sha(json.dumps(rows,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())


def transitions(rows):
    # Each pair of attempted selections follows the same search history.
    seen={}
    report=Counter()
    for k,v in rows.items():
        key=k.rsplit('/',1)[0]
        if key in seen:
            assert seen[key]==v['events']
            continue
        seen[key]=v['events']
        report['histories']+=1
        events=v['events']
        report['states']+=len(events)
        report['search_axis_changed']+=len({e['group'] for e in events})>1
        report['checkout_axis_changed']+=len({e['checkout'] for e in events})>1
        report['any_search_checkout_difference']+=any(e['group']!=e['checkout'] for e in events)
        report['final_search_checkout_difference']+=events[-1]['group']!=events[-1]['checkout']
    assert 2*len(seen)==len(rows)
    return dict(report)


def study(old,rows):
    assert old.keys()==rows.keys()
    delta={}
    stable=lambda v:{k:t for k,t in v.items() if k not in ('issue','dispatch','correct')}
    for k,v in rows.items():
        prev=old[k]
        if v==prev:continue
        assert stable(prev)==stable(v),k
        delta[k]=dict(expected=expected(k,v),before=prev['dispatch'],after=v['dispatch'],
                      prior_issue=prev['issue'],issue=v['issue'])
    return dict(metrics=metrics(rows),sha256=digest(rows),changed=delta,
                gains=sum(old[k]['correct'] is False and rows[k]['correct'] is True for k in delta),
                losses=sum(old[k]['correct'] is True and rows[k]['correct'] is False for k in delta),
                new_false_dispatch=sum(d['expected'] is False and d['before']!='dispatch' and d['after']=='dispatch'
                                       for d in delta.values()),
                uncertain_changes=sum(d['expected'] is None and d['before']!=d['after'] for d in delta.values()))


def compare(source,compact):
    from core20 import read,patch,lru_cache
    from gap21 import b
    prior='data/'+b.FINAL+'/'
    assert sha(source.encode())==SHA and len(source.encode())==899676
    panels={}
    for arm in ('v20','phrase','local','guard','strict','nonbrand','unclaimed','contained','known'):
        code=source if arm=='v20' else apply(compact,arm)
        raw=code.encode()
        assert len(raw)<900000
        # Share the loaded module per arm and initialize a separate shopper for every history.
        with patch.object(ex,'load',lru_cache(1)(ex.load)) as load:
            fresh=run(code)
            maker=signals(code)
            blanks=placeholders(code)
            profile=profile20.run(code)
            evolving=evolution20.run(code)
            assert load.cache_info().misses==1 and load.cache_info().hits==4
        if arm=='v20':
            base=fresh
            makers=maker
            unknown=blanks
            reference=profile
            history=evolving
            assert len(fresh)==224 and len(profile)==352 and len(history)==96
            assert profile==read(prior+'profile.json.xz')
            assert history==read(prior+'evolve.json.xz')
        assert evolving==history
        a=study(base,fresh)
        p=study(reference,profile)
        twin=study(brand_twin(base),brand_twin(fresh))
        challenge=study(makers,maker)
        markers=study(unknown,blanks)
        if arm in ('strict','nonbrand','unclaimed','contained','known'):
            for entry in (a,p):
                assert entry['gains']>0 and not entry['losses'] and not entry['uncertain_changes']
                assert not entry['new_false_dispatch']
                assert all(d['before']=='dispatch' and d['after']=='wrong category'
                           and d['expected'] is False for d in entry['changed'].values())
            if arm=='strict':assert twin['losses']
            else:assert not twin['changed']
            if arm in ('contained','known'):assert not challenge['changed']
            if arm=='known':assert not markers['changed']
        panels[arm]=dict(sha256=sha(raw),bytes=len(raw),added=0 if arm=='v20' else len(raw)-len(compact.encode()),
                         catalogue=a,profile=p,brand_twin=twin,supplier=challenge,placeholders=markers,
                         evolution_sha256=digest(evolving))
        print(arm,[(d['metrics']['correct'],d['gains'],d['losses'],d['new_false_dispatch'],
                    d['uncertain_changes']) for d in (a,p,twin,challenge,markers)],flush=True)
    return normalize(dict(
        scope='Synthetic prepared histories with intercepted order calls. No live calls, model scoring or race projection.',
        design='Two product pairs, 28 variants, both row and field orders and two attempted selections. Controls share inputs.',
        target='The latest explicit request sets the shelf and quantity. Two uniform-shelf attempts can both be valid. '
               'Both wrong-unit attempts must be held. Uncertain shelf or buyer evidence is observed without scoring.',
        twin='Rescore 120 of the same observations as requests for the named brand. The parser still fills a shelf. '
             'A valid brand selection may contradict its category. Never pool these results with the primary panel.',
        supplier='40 extra prepared attempts. The first four variants ask for a producer recorded under a vendor key, '
                 'on two rows alone, in a nested brand value or as a title prefix. The suffix control asks for the shelf. '
                 'Its longer producer shares a prefix only.',
        marker_values=PLACEHOLDERS,
        limitations='A veto can block a contradictory selection. It cannot change search, correct a brief, '
                    'recover an alternative, prove delivery, measure user reward or repair missed orders.',
        arms=panels,evolution=evolution20.metrics(history),catalogue_v20=base,supplier_v20=makers,markers_v20=unknown,
        unique_search_histories=transitions(base)))


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    import gap21
    result=compare(gap21.b.source('agent_v20.py'),gap21.room())
    path=HERE/'catalog21.json'
    if sys.argv[1:]:
        path.write_text(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
    assert result==json.loads(path.read_bytes())
