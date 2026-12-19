"""Offline category evidence during discovery. Preserve the ordinary selector and checkout."""
from pathlib import Path
import sys
import json
from collections import Counter

HERE=Path(__file__).resolve().parent
FORK=HERE.parent.parent
SHA='cce563984e24474ffb70432008d2a7559874547ede425a1512b1a1cd03d14a16'
ANCHOR='        self.key_memo[kind] = (self.rows_rev, best[1] if best else None)'
HOLES="""        if scan and wanted and (not best or not any(self.closest_item(v) for v in counts[best[1]])):
            a=[k for k in counts if _words(k) in (*FIELD_OWNERS,'product section','item department')]
            if len(a)==1 and len(counts[a[0]])>1 and all(x and x in counts[a[0]] for x in wanted):
                best=None,a[0]
"""
EXPLICIT=r"""        if scan and wanted and re.search(r'\b(?:sections?|shel(?:f|ves)|categor(?:y|ies)|aisles?|departments?)\b',self.request,re.I):
            a=[k for k in counts if _words(k) in (*FIELD_OWNERS,'product section','item department')]
            if len(a)==1 and len(counts[a[0]])>1 and all(x and x in counts[a[0]] and x.casefold() in self.request.casefold() for x in wanted):
                best=None,a[0]
"""
SITES=('key_table','records_of_item','item_ids','named_ids','single_ranked')
CLEAR=r"""        if scan and wanted and not any(i.told for i in self.items):
            a=[k for k in counts if _words(k) in (*FIELD_OWNERS,'product section','item department')]
            if len(a)==1 and len(counts[a[0]])>1 and all(x in counts[a[0]] and re.search(r'\b'+re.escape(x)+r'\b',self.request,re.I) for x in wanted):
                if not best or not any(self.closest_item(v) for v in counts[best[1]]) or re.search(r'\b(?:sections?|categories|aisles?)\W+'+re.escape(wanted[0]),self.request,re.I):
                    best=None,a[0]
"""


STALE=CLEAR.replace("len(counts[a[0]])>1","len({_words(v) for v in counts[a[0]]}-set(NO_NAME))>1").replace(
    "not best or not any(self.closest_item(v) for v in counts[best[1]]) or ","").replace(
    "sections?|categories|aisles?","sections?|categor(?:y|ies)|aisles?|departments?|shelves").replace(
    're.escape(wanted[0])',r"re.escape(wanted[0])+r'\b'")
BOUND=STALE.replace('scan and wanted and not any(i.told for i in self.items)','kind[-1] and wanted')
GUARD=BOUND.replace(':\n                if re.search',' and re.search').replace(
    '                    best=None','                best=None').replace('categor(?:y|ies)','categor(y|ies)').replace('(?:sections?', '(sections?')
RETAIN=GUARD.replace('if len(a)==1 and ','''if len(a)==1 and (not best or present[a[0]]==total or not any(
                    self.adopted.get(v) or self.closest_item(v) for v in counts[best[1]])) and ''')


def apply(code,arm='guard'):
    styles={'retain':RETAIN,'guard':GUARD,'rank':BOUND,'bound':BOUND,'stale':STALE,'clear':CLEAR,'holes':HOLES,'explicit':EXPLICIT,'pool':HOLES,'wide':HOLES.replace(
        'scan and wanted and (not best or not any(self.closest_item(v) for v in counts[best[1]]))','scan and wanted')}
    sites=SITES if arm not in ('pool','rank') else SITES[:-1]
    guard=styles[arm]
    assert code.count(ANCHOR)==1
    code=code.replace(ANCHOR,guard+ANCHOR)
    for name in sites:
        start=code.index('    def '+name+'(')
        pos=code.index('self.category_key()',start)
        assert pos<code.index('\n    def ',start+1)
        call='self.category_key(scan=True)'
        if arm in ('guard','retain') and name=='single_ranked':call='self.category_key() and '+call
        code=code[:pos]+code[pos:].replace('self.category_key()',call,1)
    memo="kind = 'cat',checkout,wanted,scan"
    if arm in ('guard','retain','bound','rank'):memo+=' and not any(i.told for i in self.items)'
    for before,after in [("kind = 'cat',checkout,wanted",memo),
                         ('def category_key(self,checkout=False)','def category_key(self,checkout=False,scan=False)')]:
        assert code.count(before)==1
        code=code.replace(before,after)
    return code


def libraries():
    sys.path[:0]=[str(HERE.parent/'v21-plan'),str(HERE.parent/'v20-plan')]
    import catalog21,evolution20,profile20,transfer
    return catalog21,evolution20,profile20,transfer


FAMILIES=(('Journals','Binders'),('Gaskets','Bearings'))
CASES=('clean','currency','channel','status','alias','merchant','vendor','headers','single','compete','switch',
       'opaque','unknown','missing','brand','supplier','misread','correction','generic','wrong-axis','unrequested')
PHASES=('initial','sparse','expanded','read')
CLASSES=(0,1,0,1,0,1,0)
PRICES=(14,12,9,8,1,5,4)


def fixture(agent,init,pair,mode,two,reverse,coincidence=None):
    q=init(agent.Loom,[dict(ref='dummy-783',list_price=7,line_count=1)],unit='EUR')
    q.items=[]
    q.rows.clear()
    q.roles['search']='findGoods'
    q.stock_key='stock'
    q.brief['pick']='cheapest'
    q.budget=13
    q.no_credit=True
    q.value_hits=lambda:{i:1 for i in q.rows}
    q.schemas['findGoods']={'properties':{'text':{'type':'string'}}}
    field='product_section' if mode=='alias' else 'productCategory' if mode=='headers' else 'segment' if mode=='opaque' else 'category'
    if mode=='brand':q.schemas['findGoods']['properties']['brand']={'enum':list(pair)}
    if mode=='channel':q.schemas['findGoods']['properties']['channel']={'enum':['on-site','express']}
    wanted=pair if two else pair[:1]
    subject=' and '.join(wanted)
    q.request='Get the cheapest available product from each of these sections. '+subject+'.'
    if mode=='supplier':q.request='Get the cheapest products made by '+subject+'.'
    if mode=='generic':q.request='Buy one from '+subject+'.'
    if mode=='wrong-axis':q.request='In the new section I saw these brands. Buy the cheapest from '+subject+'.'
    if mode=='misread':q.request='I need garden lighting from the outdoor department.'
    if mode=='unrequested':q.request='Buy one from the department for '+subject+'plus.'
    q.items_of_brief(dict(items=[dict(name=label,shelf=label,quantity=1,musts=[]) for label in wanted]))
    if mode=='correction':
        for item in q.items:item.told.append('Actually I meant the manufacturer, not the shelf.')
    ambiguous=mode in ('misread','unrequested','compete','switch','unknown','missing','opaque')
    brand=mode in ('supplier','wrong-axis','correction')
    expected={}
    def row(j,phase):
        i='D4-'+str(670+j)
        kind=0 if mode=='single' else CLASSES[j]
        item=dict(ref=i,title='Studio edition '+str(820+j),stock=0 if j==4 else 3,list_price=PRICES[j])
        named=j<4 or phase in ('expanded','read')
        if named and mode!='missing':
            key='department' if mode=='switch' and j in (1,3,5) else field
            item[key]='unknown' if mode=='unknown' and j in (1,3,5) else pair[kind]
        if mode=='compete':item['shelf']=pair[1-kind]
        if mode in ('brand','supplier','correction','wrong-axis'):item['brand']=pair[1-kind]
        elif mode=='currency':item['currency']='EUR'
        elif mode=='status':item['status']='ready'
        elif mode=='channel':item['channel']='on-site'
        elif mode=='vendor':item['vendor']='South'
        elif mode=='merchant':item['merchant']='East'
        if coincidence is not None and j in (5,6):
            assert mode=='brand'
            item['brand']=pair[kind]+coincidence
        if phase=='read':
            item['attributes']={('coating','mount')[kind]:('amber','ash')[j%2],'edition':'matte'}
        if named or brand:expected[i]=1-kind if brand else kind
        return dict(reversed(list(item.items()))) if reverse else item
    by_phase={}
    for step,(phase,indices) in enumerate(zip(PHASES,((0,1,2,3),(4,5,6),(4,5,6),tuple(range(7)))),1):
        q.env.step+=1
        batch=[row(j,phase) for j in indices]
        q.absorb({'listings':batch[::-1] if reverse else batch})
        assert q.rows_rev==step and len(q.rows)==(4 if phase=='initial' else 7)
        before=(q.category_key(),q.category_key(True))
        observed=[]
        for n in range(1,len(q.items)+1):
            ids=sorted(k for k,v in expected.items() if v==n-1)
            eligible=sorted([k for k in ids if k!='D4-674' and k!='D4-670'],key=lambda k:PRICES[int(k[-1])])
            pool=sorted(q.item_ids(n))
            seq=q.single_ranked(n)
            rank=q.rank_pool(n)
            expected_rank=[] if phase=='read' else eligible
            assert not ({'D4-674','D4-670'} & set(seq+rank))
            observed.append(dict(pool=pool,expected=ids,rank=rank,hits=seq,eligible=eligible,
                                 exact=ids==pool,first=rank[:1]==expected_rank[:1],hit=seq[:1]==eligible[:1],
                                 omitted=sorted(set(ids)-set(pool)),extra=sorted(set(pool)-set(ids)),
                                 facts=q.records_of_item(n),opened=len(ids) if phase=='read' else 0))
        table=sorted((name,k,count) for name,k,count,_ in q.key_table() if k in ('coating','mount'))
        assert before==(q.category_key(),q.category_key(True))
        by_phase[phase]=dict(axis=before,items=observed,table=table)
    assert not any(e['kind'] in ('crash','soft_crash') for e in q.trace)
    return dict(pages=by_phase,judged=not ambiguous)


def run(code):
    lib,_,_,transfer=libraries()
    a=lib.ex.load(code)
    return lib.normalize({'/'.join((pair[0],mode,'pair' if two else 'single','rev' if reverse else 'original')):
                          fixture(a,transfer.init,pair,mode,two,reverse)
                          for pair in FAMILIES for mode in CASES for two in (False,True) for reverse in (False,True)})


def revisions(code):
    lib,_,_,transfer=libraries()
    a=lib.ex.load(code)
    data={}
    for pair in FAMILIES:
        for two in (False,True):
            for reverse in (False,True):
                wanted=pair if two else pair[:1]
                q=transfer.init(a.Loom,[dict(ref='dummy-783',list_price=7,line_count=1)],unit='EUR')
                q.items=[]
                q.rows.clear()
                q.request='Order one from these aisles. '+' and '.join(wanted)+'.'
                q.items_of_brief(dict(items=[dict(name=x,shelf=x,quantity=1,musts=[]) for x in wanted]))
                q.schemas['lookup']={'properties':{'brand':{'enum':list(pair)}}}
                rows=[dict(ref=f'LX-{800+j}',brand=pair[1-j%2],category=pair[j%2],list_price=8+j,
                           title=f'Object {750+j}',stock=5) for j in range(4)]
                q.absorb({'listings':rows[::-1] if reverse else rows})
                result={}
                for stage in ('initial','clarified'):
                    if stage=='clarified':
                        for item in q.items:item.told.append('I meant the brand instead of the aisle.')
                    prop='brand' if stage=='clarified' else 'category'
                    expected=[sorted(row['ref'] for row in rows if row[prop]==v) for v in wanted]
                    actual=[sorted(q.item_ids(n)) for n in range(1,len(wanted)+1)]
                    result[stage]=dict(ids=actual,expected=expected,correct=actual==expected,revision=q.rows_rev)
                assert q.rows_rev==1 and not any(e['kind'] in ('crash','soft_crash') for e in q.trace)
                data['/'.join((pair[0],str(int(two)),str(int(reverse))))]=result
    return lib.normalize(data)


def ground(rows):
    """Rescore existing histories against the complete underlying assortment, including unseen class labels."""
    result={}
    for key,v in rows.items():
        if not v['judged']:continue
        mode=key.split('/')[1]
        for phase,block in v['pages'].items():
            for n,row in enumerate(block['items']):
                def owner(j):
                    if mode=='single':return 0
                    if mode in ('supplier','wrong-axis','correction'):return 1-CLASSES[j]
                    return CLASSES[j]
                ids=['D4-'+str(670+j) for j in sorted(range(4 if phase=='initial' else 7),key=lambda j:PRICES[j])
                     if j not in (0,4) and owner(j)==n]
                for source in ('rank','hits'):
                    if source=='rank' and phase=='read':continue
                    picks=row[source]
                    result[f'{key}/{phase}/{n+1}/{source}']=dict(eligible=ids,picks=picks,
                        retained=sorted(set(ids)&set(picks)),correct=ids[:1]==picks[:1])
    return result


def hidden(code):
    return ground(run(code))


def overlap(code):
    """The two cheapest items carry a matching brand before their true category is reported."""
    lib,_,_,transfer=libraries()
    a=lib.ex.load(code)
    sample={}
    for pair in FAMILIES:
        for two in (False,True):
            for reverse in (False,True):
                for suffix in ('',' Works'):
                    name='/'.join((pair[0],'brand',str(int(two)),str(int(reverse)),'full' if suffix else 'plain'))
                    sample[name]=fixture(a,transfer.init,pair,'brand',two,reverse,suffix)
    return lib.normalize(sample)


def controls(code,source,compact):
    import core22 as r, core20, prices22
    report={}
    for name in ('condition','proof','late',*core20.score.PAIRED,'last'):
        old=r.runs.expected(name)
        new=r.normalize(r.t.test(code,name))
        assert r.t.strip(new,name)==r.t.strip(old,name),name
        size=len(old) if name in ('condition','proof','late') else sum(map(len,core20.score.grouped(name,old).values()))
        report[name]=dict(cases=size,unchanged=True,sha256=r.sha(r.encode(r.t.strip(new,name)).encode()))
        print(name,size,flush=True)
    total=sum(report[n]['cases'] for n in (*core20.score.PAIRED,'last'))
    assert total==1298
    corrected=prices22.rescore(r.runs.expected('condition'))==prices22.rescore(r.t.test(code,'condition'))
    assert corrected
    cross={}
    for k,left,right in (('original',source,code),('price',prices22.apply(compact),prices22.apply(code))):
        baseline=prices22.run(left)
        assert baseline==prices22.run(right)
        cross[k]=dict(cases=len(baseline),matched=True,sha256=r.sha(r.encode(baseline).encode()))
    return dict(panels=report,answers=total,adjusted_condition_unchanged=corrected,price_interactions=cross)


def fresh(old,new):
    report={}
    for key,v in new.items():
        name=key.split('/')[1]
        for phase,b in v['pages'].items():
            before=old[key]['pages'][phase]
            assert before['axis']==b['axis']
            for group in ('all','case/'+name,'phase/'+phase):
                d=report.setdefault(group,Counter())
                d['histories_at_phase']+=1
                if not v['judged']:
                    d['uncertain_pages']+=1
                    d['changed_uncertain']+=b!=before
                    continue
                for a,p in zip(before['items'],b['items']):
                    for term in ('eligible','expected','opened'):assert a[term]==p[term]
                    d['n']+=1
                    d['extra']+=bool(p['extra'])
                    d['omitted']+=bool(p['omitted'])
                    for metric in ('exact','first','hit','facts'):
                        if metric=='first' and phase=='read' or metric=='facts' and phase!='read':continue
                        good=lambda x:x[metric] if metric!='facts' else x['facts']==x['opened']
                        d[metric+'_n']+=1
                        d[metric]+=int(good(p))
                        d[metric+'_gain']+=good(p) and not good(a)
                        d[metric+'_loss']+=good(a) and not good(p)
    return report


def latent(old,new):
    result={}
    for key,v in new.items():
        source=key.split('/')[-1]
        prior=old[key]
        assert v['eligible']==prior['eligible']
        d=result.setdefault(source,Counter())
        d['n']+=1
        d['correct']+=v['correct']
        d['gain']+=v['correct'] and not prior['correct']
        d['loss']+=prior['correct'] and not v['correct']
        d['dropped']+=bool(set(prior['retained'])-set(v['retained']))
        d['empty_correct']+=not v['eligible'] and v['correct']
    return result


def compare(source):
    from functools import lru_cache
    import core22 as r
    lib,evo,profile,_=libraries()
    assert r.sha(source.encode())==SHA==r.SHA
    compact,sizing=r.layout(source)
    raw={}
    summaries={}
    for arm in ('v21','wide','holes','explicit','clear','stale','bound','rank','guard','retain'):
        code=source if arm=='v21' else apply(compact,arm)
        assert len(code.encode())<900000
        with r.patch.object(lib.ex,'load',lru_cache(1)(lib.ex.load)):
            rows=run(code)
            hidden_rows=ground(rows)
            extra=overlap(code)
            extra_scores=ground(extra)
            same=revisions(code)
            stages=evo.run(code)
            carts=profile.run(code)
            tested=lib.run(code)
        if arm=='v21':
            first=rows
            underlying=hidden_rows
            original_overlap=extra_scores
            states=stages
            prior=carts
            checkout=tested
            assert states==r.runs.expected('evolve') and prior==r.runs.expected('profile')
            assert tested==r.runs.expected('inventory')
        raw[arm]=dict(fresh=rows,revisions=same,evolution=stages,profile=carts,catalogue=tested,overlap=extra)
        report=fresh(first,rows)
        stats=latent(underlying,hidden_rows)
        old=evo.metrics(stages)
        transitions=Counter()
        for k,history in stages.items():
            for page,out in history.items():
                before=states[k][page]
                assert out['column']==before['column']
                for field in ('grouped','attributed'):
                    transitions[field+'_gain']+=not before[field] and out[field]
                    transitions[field+'_loss']+=before[field] and not out[field]
                transitions['lost_owner']+=any((set(a)&set(b))-set(c) for a,b,c in zip(
                    before['groups'],out['expected'],out['groups']))
        dispatch={}
        for panel,a,b in (('profile',prior,carts),('catalogue',checkout,tested)):
            assert all(a[k]['dispatch']==b[k]['dispatch'] and a[k]['issue']==b[k]['issue'] for k in a)
            dispatch[panel]=dict(metrics=lib.metrics(b),unchanged=sum(a[k]==b[k] for k in a),changed_payments=0)
        corrections={stage:sum(d[stage]['correct'] for d in same.values()) for stage in ('initial','clarified')}
        summary=dict(bytes=len(code.encode()),sha256=r.sha(code.encode()),added=0 if arm=='v21' else len(code)-len(compact),
                     fresh=report,hidden=stats,evolution=old,movement=transitions,revisions=corrections,
                     overlap=latent(original_overlap,extra_scores),
                     checkout=dispatch,hidden_digest=r.sha(r.encode(hidden_rows).encode()))
        summaries[arm]=summary
        print(arm,report['all']['exact'],report['all']['exact_loss'],dict(stats['hits']),corrections,flush=True)
        if arm in ('guard','retain'):
            assert not any(v['loss'] or v['dropped'] for v in stats.values())
            assert not any(value for k,value in report['all'].items() if k.endswith('_loss') or k=='changed_uncertain')
            assert all(v==len(same) for v in corrections.values())
            assert transitions['grouped_gain'] and not any(transitions[k] for k in ('grouped_loss','attributed_loss','lost_owner'))
            assert carts==prior and tested==checkout
            if arm=='retain':
                assert not any(d['loss'] or d['dropped'] for d in summary['overlap'].values())
            else:assert all(d['loss'] and d['dropped'] for d in summary['overlap'].values())
    assert summaries['stale']['revisions']['clarified']==0
    assert summaries['bound']['hidden']['hits']['loss']>0
    assert summaries['wide']['fresh']['all']['exact_loss']>0
    supporting=controls(apply(compact,'retain'),source,compact)
    return r.normalize(dict(source=SHA,layout=sizing,selected='retain',arms=summaries,controls=supporting,
        scope='Offline prepared histories. No paid inference or store orders. Stock, budget and equal value hits are fixed. '
              'The ranking probe has model credit disabled. Full shopper controls are replayed separately.',
        visible='The labelled target contains owners known on each page. Missing or competing evidence is observed unscored. '
                'first measures the top unopened choice on the first three pages and hit uses all four.',
        ground_truth='The same histories rescored with the underlying product classes, including cheaper eligible listings '
                     'without a visible class. An empty list is correct only when no eligible row is present. '
                     'These observations overlap the visible panel and do not estimate competition scores.',
        revisions='The same listings are retained across a direct clarification. Only the desired owner changes.',
        overlap='Sixteen extra histories give the two cheapest listings a matching producer name with or without a suffix. '
                'This can keep a valid listing reachable by accident before its real class appears. The guard loses such '
                'items. Retain keeps an existing assignment on incomplete data when that field can identify an item.',
        limits='This rule cannot retrieve an unseen page, identify a missing label, infer an unspoken shelf or guarantee '
               'an end-to-end purchase. It retains the old fallback when a generic value search has no active classifier.')),raw


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    sys.path.insert(0,str(HERE))
    import core22
    from measure22 import check
    result,observations=compare(core22.b.source('agent_v21.py'))
    check('shelves22.json',result,bool(sys.argv[1:]))
    check('shelves22.json.xz',observations,bool(sys.argv[1:]))
