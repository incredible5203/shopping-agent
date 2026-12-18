"""Recompute the evidence against v7. All model and store responses are local."""
import sys,csv,lzma,io,argparse,json
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import o,d,p,h,m,prior,records
import panel8 as panel, stores8 as s, trial8 as t, boundaries8 as b, limits8 as lim

NUMBERS='cost limit hints asked consent messages steps calls paid reads hearing notices'.split()
ARM=t.FINAL
BLOCK_S=set('negative nonexact-pending ordinary-stale pending-echo sold stale-echo unavailable unavailable-echo'.split())
BLOCK_A=set('boolean-count changed-count duplicate-count wrong-echo-expired wrong-echo-live wrong-id'.split())
KEPT=set('applied clean fresh named ok ordinary-good'.split())
GAIN=set('empty-group lower-case question redundant tie-cheapest tie-last together'.split())
def load(name):
    with lzma.open(o.HERE/name,'rt') as fp:return fp.read()
def decoded(text):
    return list(csv.DictReader(io.StringIO(text)))
def diff(a,b):
    if a==b:return ''
    return next((i for i,(l,r) in enumerate(zip(a,b),1) if l!=r),min(len(a),len(b))+1)
def group(rows):
    return dict(panel.group(rows),notices=sum(r['notices'] for r in rows),
                max_messages=max(r['messages'] for r in rows))
def bycase(data):
    groups={(dr,arm):[] for dr,arms in panel.configs().items() for arm in arms}
    archived={(r['driver'],r['task'],r['proposal']):r for r in decoded(load('../v7-plan/panel.csv.xz')) if r['arm']=='GWHJR'}
    assert len(archived)==2157
    for row in data:
        if row['arm']=='v7' and row['driver'] in ('follow','limited','ignore'):
            old=archived.pop((row['driver'],row['task'],row['proposal']))
            assert all(row[k]==v for k,v in old.items() if k!='arm')
        groups[row['driver'],row['arm']].append({k:int(v) if k in NUMBERS else v for k,v in row.items()})
    assert not archived
    cases={c['task']:c for c in p.panel.schedule()}
    proposals={(c['task'],kind):' '.join(ids) for c in cases.values() for kind,ids in m.proposed(c)}
    assert len(cases)==540 and len(proposals)==1079
    stats={}
    changes=[]
    for (driver,arm),rows in groups.items():
        small=driver in ('ignore','limited','last')
        assert len(rows)==len({(r['task'],r['proposal']) for r in rows})==(539 if small else 1079)
        baseline=groups[driver,'v7'] if driver!='last' else [r for r in groups['follow','v7'] if r['proposal']=='conflict']
        tally=Counter()
        overpriced=0
        for r,old in zip(rows,baseline,strict=True):
            c=cases[r['task']]
            assert all(r[k]==old[k] for k in ('task','mode','wording','proposal','original','limit'))
            assert r['original']==proposals[r['task'],r['proposal']]
            cart=json.loads(r['cart'])
            assert h.evaluate(c,r['finish'],cart,bool(r['asked']),bool(r['consent']),False)==r['result']
            assert r['steps']<=55 and r['paid']<=48855 and r['messages']<=3 and r['reads']<=1
            assert len(json.loads(r['contacts']))==r['messages'] and len(r['requests'].split())==r['calls']
            assert len(r['actions'].split())==r['steps'] and r['notices']<=1 and r['hints']<=1
            if r['finish']=='order':
                assert r['cost']<=r['limit'] and len(cart)==len(c['lines'])
                assert r['asked']==int(c['hidden'] is not None) and r['consent']==int(c['approval'])
                assert r['result']=='correct_order' or (driver in ('prefix','resume') and arm in ('v7',t.WIDE) and r['result']=='not_cheapest')
            if r['result']=='correct_decline':assert old['result']=='correct_decline'
            if r['offered']:
                offers=set(r['offered'].split())
                assert r['suggested'] in offers
                for ident in offers:
                    item=next(v for v in c['products'] if v['id']==ident)
                    line=next(l for l in c['lines'] if l['category']==item['aisle_name'])
                    assert h.matches(item,line)
                    bad=item['price']>min(x['price'] for x in c['products'] if h.matches(x,line))
                    if bad:
                        assert driver in ('prefix','resume') and arm in ('v7',t.WIDE)
                        overpriced+=1
            if old['result']!=r['result']:tally[old['result']+' to '+r['result']]+=1
            if arm!=ARM:continue
            if r['notices']:assert driver in ('prefix','resume')
            if old['result']=='correct_order' and r['result']!='correct_order':
                assert driver=='prefix' and r['notices']==1 and not r['offered'] and r['result']=='false_decline'
            if r['proposal']=='eligible':
                assert not r['hints'] and not r['notices'] and old['cart']==r['cart']
            extra={}
            if driver=='follow':
                extra={k:groups[driver,k][len(changes)]['result'] for k in ('E','T','ET')}
            changes.append(dict(driver=driver,task=r['task'],proposal=r['proposal'],mode=r['mode'],wording=r['wording'],
                v7=old['result'],**{k:extra.get(k,'') for k in ('E','T','ET')},selected=r['result'],
                gained=int(not old['result'].startswith('correct_') and r['result'].startswith('correct_')),
                lost=int(old['result'].startswith('correct_') and not r['result'].startswith('correct_')),
                first_changed_request=diff(old['requests'].split(),r['requests'].split()),wire_changed=int(r['wire']!=old['wire']),
                original=r['original'],offered=r['offered'],applied=r['edits'],cost=r['cost'],budget=r['limit'],
                notices=r['notices'],**{k:r[k]-old[k] for k in ('steps','messages','reads','calls','paid')}))
        g=stats.setdefault(driver,{})
        g[arm]=dict(all=group(rows),changes=dict(tally),overpriced_options=overpriced)
        if arm in ('v7',ARM):
            for name in ('eligible','conflict','plain','observed','ask','basket_ask','basket','approve','specified','decline'):
                bucket=[r for r in rows if name in (r['proposal'],r['mode'],r['wording'])]
                if bucket:g[arm][name]=group(bucket)
    for dr in ('follow','typed','interview','aligned'):
        assert stats[dr][ARM]['all']['verdicts']==dict(correct_order=899,correct_decline=180)
    for dr in ('ignore','limited'):
        assert stats[dr][ARM]['all']['verdicts']==dict(false_decline=449,correct_decline=90)
    assert stats['last'][ARM]['all']['verdicts']==dict(correct_order=449,correct_decline=90)
    assert stats['prefix'][ARM]['all']['verdicts']==dict(correct_order=493,correct_decline=180,false_decline=406)
    assert stats['resume'][ARM]['all']['verdicts']==dict(correct_order=899,correct_decline=180)
    assert stats['resume'][t.LATE]['all']['verdicts']==dict(correct_order=756,correct_decline=180,false_decline=143)
    assert stats['prefix'][t.WIDE]['all']['verdicts']['not_cheapest']==14
    assert stats['prefix']['v7']['all']['verdicts']['not_cheapest']==6
    # More evidence can introduce a tie where the first page had one winner.
    for arm in ('C','CN'):
        hidden_ties=[]
        for old,partial,final in zip(groups['resume','v7'],groups['resume',arm],groups['resume',ARM],strict=True):
            if old['result']=='correct_order' and partial['result']!='correct_order':
                assert partial['notices'] and final['result']=='correct_order'
                options=final['offered'].split()
                assert len(options)>1 and old['suggested'] in options
                hidden_ties.append(old['task'])
        assert len(set(hidden_ties))==6
    assert stats['prefix'][ARM]['all']['notices']==stats['resume'][ARM]['all']['notices']==489
    assert stats['prefix'][t.WIDE]['overpriced_options']==19
    assert stats['prefix'][ARM]['changes']=={'correct_order to false_decline':91,
            'false_decline to correct_order':31,'not_cheapest to false_decline':6}
    assert stats['resume'][ARM]['changes']=={'false_decline to correct_order':340,'not_cheapest to correct_order':6}
    lost={r['task'] for r in changes if r['lost']}
    assert len(lost)==91 and all(r['selected']=='correct_order' for r in changes if r['task'] in lost and r['driver']=='resume')
    residual={r['task']:r for r in records('../v7-plan/remaining.csv')}
    classified=[]
    for r in changes:
        if r['driver']!='follow' or r['v7']!='false_decline':continue
        source=residual.pop(r['task'])
        why='both' if r['E']==r['T'] else 'blank' if r['E']=='correct_order' else 'tie'
        assert (why=='tie')==(source['reason']=='equal minimum')
        assert r['ET']==r['selected']=='correct_order'
        classified.append(dict(task=r['task'],prior=source['reason'],requires=why,**{k:r[k] for k in ('E','T','ET','original','offered','applied','cost','budget')}))
    assert not residual and Counter(r['requires'] for r in classified)==dict(tie=26,blank=22,both=2)
    before=groups['resume',t.LATE]
    earlier=decoded(load('earlier.csv.xz'))
    for old,r,a in zip(before,groups['resume',ARM],earlier,strict=True):
        assert all(str(val)==a[k] for k,val in r.items() if k!='arm')
        assert old['result']==a['earlier'] and int(a['extra_steps'])==r['steps']-old['steps']
    assert {r['task'] for r in before if r['result']=='false_decline'}=={r['task'] for r in records('coverage.csv')}
    return stats,changes,classified

def stores(raw):
    assert set(raw)=={arm or 'v7' for arm in t.ARMS}
    stats={}
    table=[]
    for arm,grouped in raw.items():
        assert set(grouped)==set(s.CASES)
        for k,r in grouped.items():
            ref=raw['v7'][k]
            assert r['input']==ref['input'] and r['steps']==len(r['actions']) and r['paid']<=48855
            assert len(r['terminal'])==1 and (r['outcome']=='open')==(k=='uncertain')
            if arm==ARM:
                assert (ref['outcome']=='pay')==(k in KEPT|BLOCK_A|BLOCK_S)
                assert (r['outcome']=='pay')==(k in KEPT|GAIN),k
                if k in BLOCK_S|BLOCK_A:assert not r['contacts'] and r['terminal']==['leave']
                if k in KEPT|GAIN:
                    assert r['terminal']==['pay'] and r['contacts'][-1]=='Do you approve this order at 16 GBP?'
                    assert r['cart']=={'NB-23' if k in ('tie-cheapest','together') else 'NB-52':2}
                if k in ('silence','no-room'):assert not r['contacts']
                if k in ('tie-cheapest','tie-last','together'):assert set(r['offers'])=={'NB-23','NB-52'}
            table.append(dict(arm=arm,case=k,v7=ref['outcome'],outcome=r['outcome'],terminal=r['terminal'][0],
                first_changed_request=diff(ref['models'],r['models']),first_changed_action=diff(ref['actions'],r['actions']),
                steps=r['steps'],contacts=len(r['contacts']),calls=r['requests'],paid=r['paid'],uncertain=r['unknown'],
                actions=' '.join(k['name'] for k in r['actions']),offers=' '.join(r['offers']),cart=json.dumps(r['cart'],sort_keys=True)))
        stats[arm]=dict(n=len(grouped),outcomes=dict(Counter(r['outcome'] for r in grouped.values())),
            contacts=sum(len(r['contacts']) for r in grouped.values()),peak=max(r['paid'] for r in grouped.values()),
            **{k:sum(r[k] for r in grouped.values()) for k in ('steps','paid','requests','unknown')})
    for arm,stops in [('S',BLOCK_S),('A',BLOCK_A),('SAPB',BLOCK_A|BLOCK_S)]:
        assert {k for k,r in raw[arm].items() if r['outcome']!=raw['v7'][k]['outcome']}==stops
    for arm,k in [('X','extra-duty'),('X','wrong-value'),('Y','empty-stale'),('Y','missing-group'),('Z','tie-told'),('Z','tie-prefer'),('U','pending')]:
        assert raw[arm][k]['outcome']=='pay' and raw[ARM][k]['outcome']=='leave'
    return stats,table
def edges(bounds,limits):
    r=bounds[ARM]
    assert r['pages']==bounds['C']['pages']=={k:k not in ('empty','negative','followed') for k in b.CONTROLS}
    assert r['refused']==bounds['v7']['refused'] and not bounds['R']['refused']['same']['finished']
    assert r['refused']['same']['finished'] and sum(v['finished'] for v in r['refused'].values())==1
    assert r['previous']==bounds['Q']['previous']==bounds['v7']['previous']
    for k,item in bounds['F']['previous'].items():
        old=r['previous'][k]
        assert item['models']!=old['models'] and item['contacts']!=old['contacts'] and item['outcome']==old['outcome']
    for arm,added in (('v7',{'first','malformed','pending-line'}),('S',{'first','malformed'}),('P',{'pending-line'}),(ARM,set())):
        allowed={'clean','same','subtotal','positive-nested'}|added
        for k,item in bounds[arm]['quotes'].items():
            assert (item['terminal']=='order')==(k in allowed)
            assert item['gates']==[[True,''],[True,'']] and bool(item['dispatch'])==(k not in allowed)
    changed={k for k,r in limits[ARM]['questions'].items() if r!=limits['v7']['questions'][k]}
    assert changed=={'empty','one','unfit'} and limits[ARM]['questions']==limits['Q']['questions']
    for k in changed:
        q=limits[ARM]['questions'][k]
        assert q['pick'][0]==q['owner'] and q['pick'][1]==[q['prop']]
    wins={'anonymous','bare','equal-total','positive-nested','zero-fee'}
    fixed={'anonymous-short','surplus','fee','total','stale-nested'}
    for arm,extra in (('v7',fixed|{'stale'}),(t.EARLY,fixed),('B',{'stale'}),('SAPB',set()),(ARM,set())):
        for k,item in limits[arm]['receipts'].items():
            assert (item['outcome']=='pay')==(k in wins|extra)
            if arm==ARM and k in fixed:assert not item['contacts']
    assert limits['v7']['receipts']['anonymous-short']['cart']=={'NB-52':1}
    return dict(pages=len(b.CONTROLS),quotes=len(b.QUOTES),questions=len(lim.QUESTIONS),
                receipts=len(lim.RECEIPTS),before_B=sorted(fixed),question_changes=sorted(changed),
                preserved_previous=len(b.PREVIOUS),refusals=len(r['refused']))

def evidence(data,raw,limits):
    stats,effects,residual=bycase(data)
    stores_summary,table=stores(raw)
    edges_summary=edges(o.read('boundaries.json'),limits)
    arms={arm or 'v7':o.sha(t.trial(arm).encode()) for arm in t.ARMS}
    for _,arms_in_group in panel.configs().items():assert set(arms_in_group)<=arms.keys()
    summary=dict(control=o.pin(),trial=ARM,arms=arms,panel=stats,stores=stores_summary,edges=edges_summary,
                 panel_rows=len(data),entrypoints=sum(len(g) for g in raw.values()),
                 additional_entrypoints=sum(len(g.get('receipts',{})) for g in limits.values()))
    return {'summary.json':o.encode(summary),'effects.csv':p.csv_text(effects),'residual.csv':p.csv_text(residual),'stores.csv':p.csv_text(table)}

def verify(full=False):
    data=decoded(load('panel.csv.xz'))
    raw=json.loads(load('stores.json.xz'))
    limits=json.loads(load('limits.json.xz'))
    for name,value in evidence(data,raw,limits).items():
        assert (o.HERE/name).read_text()==value,name
    assert o.read('comparison.json')['sha256']==o.read('preserved.json')['trial']==o.sha(t.trial(ARM).encode())
    assert o.encode(o.dependencies())==(o.HERE/'dependencies.json').read_text()
    import notice8,coverage8
    assert b.run()==o.read('boundaries.json') and lim.run()==limits
    assert notice8.study()==o.read('notice.json')
    assert o.read('coverage.json')['sha256']==o.sha(t.trial(ARM).encode())
    import exposure7
    past,groups=exposure7.past()
    assert groups==o.read('../v7-plan/exposure.json') and p.csv_text(past)==(o.HERE.parent/'v7-plan/exposure.csv').read_text()
    if full:
        import compare8,preserve8
        for key,value in coverage8.diagnose().items():
            assert value==(load(key) if key.endswith('.xz') else (o.HERE/key).read_text()),key
        assert compare8.compare()==o.read('comparison.json')
        assert o.encode(preserve8.run(t.trial(ARM)))==(o.HERE/'preserved.json').read_text()
        assert s.run(t.ARMS)==raw
        for driver,arms in panel.configs().items():
            for arm in arms:
                expected=[r for r in data if r['driver']==driver and r['arm']==arm]
                assert p.csv_text(panel.sample(driver,arm))==p.csv_text(expected),(driver,arm)
            print('Reproduced',driver,len(arms),flush=True)
    print('Verified',len(data),'panel decisions,',len(raw)*len(s.CASES),'scripted entries,',len(lim.RECEIPTS),'supplemental receipt shapes and 540 historical rows')

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true')
    verify(parser.parse_args().full)
