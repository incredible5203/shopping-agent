"""Read-only cross-checks by default. Write derived tables only with --record."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
from trial41 import check as check_sizes
import panels40 as release
import turns41 as turns, answers41 as answers, map41
def check(name,content):
    if '--record' in sys.argv:(HERE/name).write_text(content)
    assert (HERE/name).read_text()==content,name
def summary(name,data):
    check(name,json.dumps(data,sort_keys=True,indent=1)+'\n')
def digest(seq):
    return sha(json.dumps(seq,sort_keys=True).encode())
def review_replay():
    controls=release.expected()
    replay=packed('replay.json.xz')
    assert set(replay)=={a+'/'+k for k in controls for a in ('B','Y')}
    assert release.digests(controls)==rel.read('agent-panels.json')['groups']
    for k,data in controls.items():
        assert data==replay['B/'+k]==replay['Y/'+k],k
    assert sum(len(v) for k,v in controls.items() if k!='causes')==1733
    assert len(controls['causes'])==24
    return {k:dict(records=len(data),targets=sum(str(r.get('grade'))=='1' for r in data) if 'grade' in data[0] else None) for k,data in controls.items()}
def review_cart():
    d=read('cart.json')
    old=packed('../v40-plan/cart.json.xz')
    checks={k[2:]:dict(sha256=digest(v),records=len(v)) for k,v in old.items() if k.startswith('B/')}
    assert d=={a+'/'+k:v for a in ('B','Y') for k,v in checks.items()}
    assert sum(x['records'] for x in checks.values())==2560
    return [r for r in rows('../v40-plan/baskets.csv') if r['arm']=='B']
def review_field():
    obs=rows('vocabulary.csv')
    pairs=rows('public.csv')
    assert len(obs)==2998 and len(pairs)==516
    key=lambda r:tuple(r[k] for k in ('race','world','episode','step','digest'))
    assert [key(r) for r in pairs]==[key(r) for r in obs if r['category']=='one_at_a_time']
    older=[r for r in rows('../v40-plan/followups.csv') if r['answer']=='one_at_a_time']
    for r,x in zip(pairs,older,strict=True):
        assert all(r[k]==x[k] for k in ('race','world','episode','step','following'))
        assert r['reply']==x['next_reply'] and bool(int(r['slot']))==bool(int(x['literal_subset']))
    byworld=[]
    for old in rows('../v40-plan/worlds.csv'):
        w=old['world']
        match=lambda r:r['world']==w and r['race']==old['race']
        group=list(filter(match,obs))
        cases=list(filter(match,pairs))
        assert len(group)==int(old['answers']) and len(cases)==int(old['one_at_a_time'])
        c=Counter()
        for r in cases:
            k='later' if int(r['slot'])>1 else 'first' if int(r['slot']) else 'unpaired'
            c[k]+=1
            c[k+'_fact']+=r['reply']=='disclosure'
            c['no_next']+=r['following']=='none'
            c['cue_first']+=r['words']=='first'
            c['cue_later']+=r['words']=='later'
        for r in group:
            assert r['B']=='lost'
            for arm in ('V','H','J','Z','Y'):
                assert r[arm] in ('lost','crowded')
                if r[arm]=='crowded':c[arm if r['category']=='one_at_a_time' else arm+'_other']+=1
        assert c['first']+c['later']==int(old['one_at_a_time_narrowed'])
        assert c['first_fact']+c['later_fact']==int(old['one_at_a_time_narrowed_disclosed'])
        byworld.append(dict(race=old['race'],world=w,all_replies=len(group),requests=len(cases),**{k:c[k] for k in
            'no_next first first_fact later later_fact unpaired cue_first cue_later V V_other H H_other J J_other Z Z_other Y Y_other'.split()}))
    check('worlds.csv',table(byworld))
    return {k:sum(r[k] for r in byworld) for k in list(byworld[0])[2:]}
def response_check():
    data=rows('responses.csv')
    tests=list(answers.variants())
    result={}
    for arm in ('B','V','H','J','P','Z','Y'):
        records=[r for r in data if r['arm']==arm]
        assert [tuple(x[k] for k in ('reply','envelope','parser','context')) for x in records]==tests
        if arm=='B':before=records
        changed=[r for x,r in zip(before,records) if {**x,'arm':arm}!=r]
        if arm=='Y':
            for r in changed:
                assert r['envelope'] in ('value','answer','reply','string') and r['context'] in ('normal','delivery') and r['parser']=='blank'
                assert r['reply'] in ('standard','equivalent','other','turns','first','questions','priority','separate answer')
                assert r['status']=='crowded' and r['queue']=="[(1, ['material'], False)]" and r['done']=='[]'
                assert r['proof']=='0' and r['active']=='[]' and r['remaining']=='1'
        result[arm]=dict(total=len(records),changed=len(changed),outside=sum(x['context'] not in ('normal','delivery') for x in changed),
              envelope=sum(x['envelope'] not in ('answer','value','string','reply') for x in changed),
              parsed=sum(x['parser']!='blank' for x in changed))
    assert len(data)==7*len(tests) and result['V']['envelope'] and result['P']['outside']
    return result

def first_model(x,y):
    for i,(l,r) in enumerate(itertools.zip_longest(x['models'],y['models']),1):
        if l!=r:return i,(l or ['end'])[0],(r or ['end'])[0]
    return 0,'',''
def evaluate():
    data=packed('turns.json.xz')|packed('extra-turns.json.xz')
    ids=list(turns.designs())
    assert len(set(ids))==len(ids)==670 and set(data)==set(ARMS)
    assert data['B']==data['X']
    changes=[]
    counts=[]
    bykind=defaultdict(Counter)
    labels='n before target won lost order wrong new_wrong wrong_switch hold open action_diff retry change_amount extra_contacts extra_calls extra_steps extra_micro max_micro max_steps max_calls max_contacts'.split()
    basket=lambda x:(x['end'],x['lines'],x['amount'])
    for a in ARMS:
        stats=defaultdict(Counter)
        for i,(d,x,y) in enumerate(zip(ids,data['B'],data[a],strict=True)):
            panel,p,style,flip,reply,phrase,reader,steps,latency=d
            for r in (x,y):
                assert (r['panel'],r['product'],r['style'],r['requested_first'],r['policy'],r['phrasing'],r['reader'],r['steps_allowed'],r['latency'])==(
                      panel,turns.FAMILIES[p][0],style,1-flip,reply,phrase,reader,steps,latency)
                assert r['steps']<=steps and r['contacts']<=2 and r['micro']<=48855
                assert r['contacts']==bool(r['first'])+bool(r['second'])
                if r['grade']:assert r['amount']==2200 and r['end']=='order'
            changed=x['actions']!=y['actions']
            win=bool(y['grade'] and not x['grade'])
            loss=bool(x['grade'] and not y['grade'])
            wrong=lambda t:t['end']=='order' and not t['grade']
            for c in (stats[panel],bykind[a,panel,style,reader]):
                c.update(dict(n=1,before=x['grade'],target=y['grade'],won=win,lost=loss,order=y['end']=='order',
                    wrong=wrong(y),new_wrong=wrong(y) and not wrong(x),wrong_switch=wrong(x) and wrong(y) and basket(x)!=basket(y),
                    hold=y['end']=='decline',open=y['end']=='open',action_diff=changed,retry=bool(y['second']),
                    change_amount=x['amount']!=y['amount']))
                for k in ('contacts','calls','steps','micro'):
                    c['max_'+k]=max(c['max_'+k],y[k])
                    c['extra_'+k]+=y[k]-x[k]
            if changed or x['models']!=y['models'] or basket(x)!=basket(y):
                n,before,after=first_model(x,y)
                changes.append(dict(arm=a,case=i,panel=panel,style=style,product=y['product'],reader=reader,wording=reply,
                        first_label=y['requested_first'],first_model=n,old_stage=before,new_stage=after,
                        **{prefix+'_'+k:t[k] for prefix,t in [('old',x),('new',y)] for k in
                           'first second observed grade end lines amount contacts calls steps micro'.split()}))
            if a=='Y':
                assert not loss and (not wrong(y) or wrong(x) and basket(x)==basket(y))
                assert (x['first'],x['answer1'])==(y['first'],y['answer1'])
                if changed:
                    assert not flip and reader in ('empty first','empty all') and style in ('direct','preference')
                    assert x['contacts']==1 and y['contacts']==2 and y['field'] in y['second'] and 'color' not in y['second']
                    assert x['end']==y['end']=='order' and (win or basket(x)==basket(y))
                    left,right=([e for e in t['events'] if e['step']=='hear_answer'][0] for t in (x,y))
                    assert left['kind']=='lost' and right['kind']=='crowded' and left['free']==right['free']==1
                    assert len(left['done'])==2 and not right['done'] and not left['active'] and not right['active']
                    assert right['split']!='None' and right['queue']!='[]'
                    assert n and (win or reader=='empty all')
                else:
                    assert all(x[k]==y[k] for k in x if k!='events'),(i,x,y)
        for k,r in stats.items():counts.append(dict(arm=a,panel=k,**{j:r[j] for j in labels}))
    check('changes.csv',table(changes))
    check('comparisons.csv',table(counts))
    check('scopes.csv',table([dict(arm=a,panel=k,style=i,reader=m,**{j:r[j] for j in labels}) for (a,k,i,m),r in bykind.items()]))
    checks=rows('visits.csv')
    for r in checks:assert digest(data[r['arm']][int(r['case'])])==r['digest'],r
    assert len(checks)==112
    assert any(r['lost'] for r in counts if r['arm']=='N')
    final=[r for r in counts if r['arm']=='Y']
    assert [sum(r[k] for r in final) for k in ('n','before','target','won','lost','action_diff','extra_contacts','extra_calls','extra_steps','extra_micro')]==[670,274,323,49,0,49,49,55,185,18050]
    assert all((r['first_model'],r['old_stage'],r['new_stage'])==(9,'loop','hear') for r in changes if r['arm']=='Y')
    assert not any(r['action_diff'] for r in counts if r['arm']=='Z')
    return final


def decision_points():
    cases=rows('../v39-plan/after-v38/purchase.csv')
    classes={(r['group'],r['tag']):r['intervention'] for r in rows('../v39-plan/after-v38/breakdown.csv')}
    assert len({(x['group'],x['case']) for x in cases})==len(cases)==1680
    before=packed('../v40-plan/cart.json.xz')
    groups=defaultdict(Counter)
    control=Counter()
    for x in cases:
        panel,case=x['group'],x['case']
        tag,answer,flip,limit,lines,policy=case.split('/')
        reason=classes[panel,tag]
        old=before['B/'+panel][case]
        assert old['after']==x['result'] and bool(old['unproven'])==bool(int(x['incomplete']))
        for g in (groups[panel,reason,lines],control):
            g['n']+=1
            g[x['result']]+=1
            g['incomplete']+=int(x['incomplete'])
            if x['result']=='wrong':
                assert x['terminal']=='pay' and x['ranked']=='0' and x['bad_edit']=='1' and x['cart_blocks']=='0'
                g['contact']+=int(x['bad_contact'])
                g['unknown']+=bool(x['unknown'])
                g['price']+=bool(x['early_choice'])
                g['proposal']+=int(x['proposal'])
                g['prior']+=bool(x['early_conflicts'])
                g['direct']+=bool(x['direct'])
                g['nested']+=bool(x['nested'])
                g['incomplete_wrong']+=int(x['incomplete'])
                g['with_both']+=bool(x['direct'] and x['nested'])
                g['none']+=not x['early_conflicts']
                for arm in ('I','E','F','IEF','NIEF'):
                    earlier=before[arm+'/'+panel][case]
                    g[arm+'_won']+=earlier['after']=='correct'
                    g[arm+'_wrong_change']+=earlier['after']=='wrong' and earlier['new']!=old['new']
                    g[arm+'_miss']+=earlier['after']=='miss'
    report=[dict(panel=p,condition=k,lines=t,**{j:c[j] for j in control}) for (p,k,t),c in sorted(groups.items())]
    check('payment-paths.csv',table(report))
    return dict(control)


def interpreters():
    import wording41 as words
    items=rows('wording.csv')
    assert [(x['group'],int(x['split']),x['reply']) for x in items]==list(words.samples())
    assert len(set(x['reply'] for x in items))==len(items)==166
    assert all(int(x['cue'])==words.cue(x['reply']) for x in items)
    result=[]
    for arm in ('B','cue','V','H','J','P','Z','Y'):
        for k in sorted({x['group'] for x in items}):
            rs=[x for x in items if x['group']==k]
            pos=sum(int(x['split']) for x in rs)
            true=sum(x['split']==x[arm]=='1' for x in rs)
            false=sum(x['split']=='0' and x[arm]=='1' for x in rs)
            result.append(dict(arm=arm,group=k,n=len(rs),positive=pos,detected=true,missed=pos-true,false_alarms=false))
            if arm=='Y':assert not false and (k!='clear' or pos==true)
    check('interpretation.csv',table(result))
    return {k:dict(n=len(items),**{field:sum(r[field] for r in result if r['arm']==k) for field in
                ('positive','detected','missed','false_alarms')}) for k in ('B','cue','V','H','J','P','Z','Y')}

def inherited(arm):
    t=read('inherited-'+arm+'.json')
    b=rel.read('agent-tests.json')['groups']
    assert t.keys()==b.keys() and len(t)==243
    comp=t['compare']
    assert comp['control']==dict(sha256=rel.SHA,bytes=rel.SIZE,build=BUILD)
    assert comp['changed']==['Interview._state','Interview.hear_answer','Interview.send'] and not comp['new_matches']
    assert comp['sha256']==sha(trial(arm).encode()) and comp['bytes']==len(trial(arm).encode()) and comp['trial']==arm
    assert comp['peers']==rel.read('audit.json')['peers']==529 and comp['reachable']==1138
    hist=t['history']
    assert hist['checks']==b['history']['checks'] and hist['verified'] and hist['records']==32
    ordinary=set(t)-{'history','compare'}
    norm={k for k in ordinary if t[k].get('normalized')}
    for k in ordinary:
        assert t[k]['equal']
        if k in norm:
            assert b[k]['normalized'] and t[k]['expected']==b[k]['expected']
            assert t[k]['actual']['records']==b[k]['actual']['records']
        else:assert t[k]==b[k],k
    assert len(norm)==20
    return dict(groups=len(t),normalized=len(norm),identical=len(ordinary)-len(norm),history=hist['checks'],comparison=comp)

NEXT='8766c26cf3faf6f80488cd298d2eb981a15e5f5073e241d87e8fb2b345588bfd'
BUILD='f9de0b7ff5e77696c40d2775c7428ebe50e8f005'


FREEZE='2d3b438acb371070597bf19d04b25314c88f474d'
def pressure():
    import margin41
    data=packed('margin.json.xz')
    counts=defaultdict(Counter)
    assert set(data)=={'B','Z','Y'}
    assert all(x['actions']==z['actions'] for x,z in zip(data['B'],data['Z'],strict=True))
    cases=list(margin41.controls())
    assert len(set(cases))==len(cases)==288
    out=[]
    for i,(case,x,y) in enumerate(zip(cases,data['B'],data['Y'],strict=True)):
        target,read,p,steps,latency=case
        for r in (x,y):
            assert (r['target'],r['reader'],r['phrasing'],r['steps_allowed'],r['latency'])==case
            assert r['steps']<=steps and r['micro']<=48855 and r['contacts']<=2
        k=target,read,latency
        b=counts[k]
        won=x['grade']<y['grade']
        lost=x['grade']>y['grade']
        wrong=lambda r:r['end']=='order' and not r['grade']
        changed=x['actions']!=y['actions']
        moved=wrong(y) and (not wrong(x) or (x['lines'],x['amount'])!=(y['lines'],y['amount']))
        b.update(dict(n=1,before=x['grade'],after=y['grade'],gained=won,lost=lost,changed=changed,changed_wrong=moved,
              contacts=y['contacts']-x['contacts'],calls=y['calls']-x['calls'],steps=y['steps']-x['steps'],
              micro=y['micro']-x['micro'],new_open=y['end']=='open' and x['end']!='open'))
        if changed:
            assert x['first']==y['first'] and x['answer1']==y['answer1']
            out.append(dict(case=i,target=target,reader=read,steps_allowed=steps,latency=latency,product=x['product'],
                    **{a+'_'+k:z[k] for a,z in [('old',x),('new',y)] for k in
                       'grade observed end lines amount contacts calls steps micro'.split()}))
    check('margin-changes.csv',table(out))
    result=[dict(target=k[0],reader=k[1],latency=k[2],**r) for k,r in counts.items()]
    check('margin.csv',table(result))
    assert not any(r['lost'] or r['changed_wrong'] or r['new_open'] for r in result)
    assert sum(r['gained'] for r in result)==132 and sum(r['contacts'] for r in result)==264
    return result


def source_of_gain():
    all_runs=packed('turns.json.xz')|packed('extra-turns.json.xz')
    records=packed('delivery.json.xz')
    assert len(records)==len({(r['arm'],r['case']) for r in records})==18
    for r in records:
        assert r['row']==all_runs[r['arm']][r['case']]
        delivery,state=r['evidence']
        assert delivery['phase']=='receipt' and delivery['covers']==[[]] and delivery['gate']==delivery['process']==0
        assert state['phase']=='settlement' and state['free']==1
        assert (state['status']=='crowded')==bool(r['row']['grade'])
    data=packed('reader.json.xz')
    ids={str(i) for i,x in enumerate(turns.designs()) if x[0] in ('reader','transfer','new replies','missing under pressure','duty reader')}
    assert set(data)=={'B','Y'} and ids==set(data['B'])==set(data['Y']) and len(ids)==276
    diff=defaultdict(Counter)
    details=[]
    for i in sorted(map(int,ids)):
        x,y=[data[a][str(i)] for a in ('B','Y')]
        basic,original=[all_runs[a][i] for a in ('B','Y')]
        k=y['panel'],y['reader']
        c=diff[k]
        c.update(dict(n=1,key_before=basic['grade'],key_after=original['grade'],before=x['grade'],after=y['grade'],
                  gained=x['grade']<y['grade'],lost=x['grade']>y['grade'],extra_contacts=y['contacts']-x['contacts'],
                  extra_calls=y['calls']-x['calls'],extra_steps=y['steps']-x['steps'],extra_micro=y['micro']-x['micro']))
        for v,w in [(basic,x),(original,y)]:
            assert all(v[f]==w[f] for f in ('panel','request','reader','style','first','answer1','second','answer2','observed'))
            assert w['steps']<=w['steps_allowed'] and w['contacts']<=2 and w['micro']<=48855
        assert x['grade']<=y['grade'] and x['end']==y['end']
        if x['actions']!=y['actions']:
            assert y['contacts']==x['contacts']+1==2 and y['observed']
            if not y['grade']:assert x['lines']==y['lines'] and x['amount']==y['amount']
            details.append(dict(case=i,panel=y['panel'],reader=y['reader'],first=y['first'],reply=y['answer1'],second=y['second'],
                answer=y['answer2'],stored=repr([e['active'] for e in y['events'] if e['step']=='hear_answer'][-1]),
                old=x['grade'],new=y['grade'],with_key=original['grade'],before=x['lines'],after=y['lines'],amount=y['amount'],
                calls=y['calls']-x['calls'],steps=y['steps']-x['steps'],micro=y['micro']-x['micro']))
    summary=[dict(panel=p,reader=k,**c) for (p,k),c in diff.items()]
    check('reader.csv',table(summary))
    check('reader-changes.csv',table(details))
    assert len(details)==49 and sum(r['new'] for r in details)==43
    assert all((r['stored']=='[]')==(r['reader']=='empty all') for r in details)
    return summary


def openings():
    import open41
    d=packed('opening.json.xz')
    control=packed('reader.json.xz')
    assert set(d)=={'B','D','F','FY','Y'}
    baseline=d['B']['rows']
    assert len(baseline)==468
    labels=dict(open41.designs())
    buckets=[]
    for a,data in d.items():
        src=open41.variant(a).encode()
        assert sha(src)==data['sha256'] and len(src)==data['bytes'] and len(src)+89<900000
        maps=defaultdict(Counter)
        assert data['rows'].keys()==baseline.keys()==labels.keys()
        for key,r in data['rows'].items():
            if key in control['B'] and a in control:assert r==control[a][key]
            x=baseline[key]
            assert x['request']==r['request'] and r['steps']<=r['steps_allowed'] and r['micro']<=48855 and r['contacts']<=2
            c=maps[r['panel'],r['reader']]
            wrong=lambda t:t['end']=='order' and not t['grade']
            moved=wrong(r) and (not wrong(x) or (r['lines'],r['amount'])!=(x['lines'],x['amount']))
            c.update(dict(n=1,before=x['grade'],after=r['grade'],won=x['grade']<r['grade'],lost=x['grade']>r['grade'],
                 different_wrong=moved,extra_calls=r['calls']-x['calls'],extra_contacts=r['contacts']-x['contacts'],
                 extra_steps=r['steps']-x['steps'],extra_micro=r['micro']-x['micro']))
            if a=='Y' and r['panel']=='other need':assert x['actions']==r['actions'] and x['grade']==r['grade']
        for k,r in maps.items():buckets.append(dict(arm=a,panel=k[0],reader=k[1],**r))
    check('opening.csv',table(buckets))
    result={k:dict(**{f:sum(x[f] for x in buckets if x['arm']==k) for f in ('n','before','after','won','lost','different_wrong','extra_contacts')}) for k in d}
    assert result['Y']['lost']==result['Y']['different_wrong']==0 and result['Y']['won']==43
    assert all(result[a]['lost'] for a in ('F','FY','D'))
    return result


def verify():
    assert __debug__ and Path.cwd()==rel.ROOT
    for name in rel.SOURCES:assert rel.git(FREEZE,F/name)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v40.json')==(F/'agent_v40.json').read_bytes()
    assert rel.read('../../agent_v40.json')['build_commit']==BUILD
    assert rel.git(BUILD,F/'dist/agent.py')==BASE.encode()
    assert sha(trial('Y').encode())==NEXT and check_sizes()==read('sizes.json')
    graph,entries=map41.build()
    assert graph==packed('dependencies.json.xz') and entries==(HERE/'related.csv').read_text()
    n=len({r['method'] for r in rows('related.csv')})
    assert (len(graph['functions']),len(graph['fields']),n)==(1138,529,232)
    data=dict(freeze=FREEZE,control=rel.SHA,selected='Y',distinct_methods=n,panels=review_replay(),orders=review_cart(),
              decision_points=decision_points(),positions=review_field(),replies=response_check(),wording=interpreters(),
              episodes=evaluate(),openings=openings(),evidence=source_of_gain(),pressure=pressure(),inherited=inherited('Y'),rejected=inherited('Z'))
    files=sorted(p for p in HERE.iterdir() if p.is_file() and p.name not in ('README.md','summary.json'))
    files.extend([T/k for k in ('agent-tests.json','agent-panels.json','source.json','audit.json','gates.json')])
    files.extend([J/k for k in ('summary.json','followups.csv','worlds.csv','cart.json.xz','answers.csv','state.csv','baskets.csv','duties.csv')])
    files.extend([J.parent/'v39-plan'/k for k in ('settlement.csv','equivalence.csv','competition.csv','dialogue.csv','challenge.csv',
               'after-v38/purchase.csv','after-v38/breakdown.csv')])
    data['inputs']={str(p.relative_to(F)):sha(p.read_bytes()) for p in files}
    summary('summary.json',data)
    print('Verified',data['inherited']['groups'],'groups, 1733 release records plus 24 paired traces, 2560 purchase cases per arm, 2998 archived replies, 490 transitions, 166 texts, 112 visits and 16 x 670 episodes.')
if __name__=='__main__':verify()
