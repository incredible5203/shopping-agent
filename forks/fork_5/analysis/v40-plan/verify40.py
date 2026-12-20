"""Verify the frozen baseline, matched records and scope of the next decision."""
from pathlib import Path
import sys,io,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
import exercise39 as release
FREEZE='025aefd8c5f0ca31364ea1574dc7567cb074c404'
BUILD='4a8d3470e85cdbb7a3fea9f09a62736fceba4e65'
NEXT='9db299bf9a00b9c060479f37dd0083b012cf6b3982f84dc69b03207626b3d58d'
def rows(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))
def packed(name):return json.loads(lzma.decompress((HERE/name).read_bytes()))
def check(name,s):
    f=HERE/name
    if '--record' in sys.argv:f.write_text(s)
    assert f.read_text()==s,name
def table(name,rs):
    f=io.StringIO()
    out=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
    out.writeheader()
    out.writerows(rs)
    check(name,f.getvalue())
def counts(pairs):
    n=lambda fn:sum(fn(x,y) for x,y in pairs)
    return dict(n=len(pairs),before=n(lambda x,y:int(x['grade'])),after=n(lambda x,y:int(y['grade'])),
        gains=n(lambda x,y:x['grade']<y['grade']),losses=n(lambda x,y:x['grade']>y['grade']),
        changed=n(lambda x,y:x!=y),different_wrong=n(lambda x,y:y['grade']=='0' and (x.get('lines'),x['end'])!=(y.get('lines'),y['end'])),
        omissions=n(lambda x,y:y.get('covered')=='False'),new_omissions=n(lambda x,y:x.get('covered','')>y.get('covered','')),
        recovered=n(lambda x,y:x.get('covered','')<y.get('covered','')),
        changed_holdouts=n(lambda x,y:x.get('intent')=='retain' and x!=y),
        contacts=n(lambda x,y:int(y['contacts'])-int(x['contacts'])),calls=n(lambda x,y:int(y['calls'])-int(x['calls'])),
        steps=n(lambda x,y:int(y['steps'])-int(x['steps'])),micro=n(lambda x,y:round((float(y['cost'])-float(x['cost']))*1e6)),
        peak=max(round(float(y['cost'])*1e6) for x,y in pairs))
def identity(r):
    return tuple(r[k] for k in ('product','field','style','request','requested_first','tolerant','phrasing','intent'))
def grouped(name,n):
    arms=defaultdict(list)
    for r in rows(name+'.csv'):
        arms[r.pop('arm')].append(r)
        assert int(r['contacts'])<=1 and int(r['steps'])<=30 and float(r['cost'])<=.048855
    keys=list(map(identity,arms['B']))
    assert len(set(keys))==len(keys)==n
    assert all(list(map(identity,v))==keys for v in arms.values())
    return arms

def matched():
    old=release.panel_expected()
    d=packed('panels.json.xz')
    assert set(d)=={a+'/'+k for k in old for a in ('B','R')}
    result={}
    changes=[]
    def record(group,i,x,y):
        if x==y:return
        assert x['end']==y['end']=='order' and x['grade']<=y['grade']=='1'
        assert x['contacts']==y['contacts']=='1' and y['amount']=='2200' and y['observed']=='True'
        assert int(y['steps'])<=30 and float(y['cost'])<=.048855 and x['calls']==y['calls']
        if x['grade']=='0':assert x['amount']=='1200' and x['observed']=='False'
        else:assert x['lines']==y['lines'] and x['amount']==y['amount']
        changes.append(dict(panel=group,index=i,product=x['product'],style=x.get('style',x['template']),
            order=x['requested_first'],tolerant=x['tolerant'],reply=x['phrasing'],old=x['grade'],new=y['grade'],
            **{side+'_'+key:z.get(key,'') for side,z in [('before',x),('after',y)] for key in
               ['question','lines','amount','steps','contacts','calls','cost','seconds','actions']}))
    for k,b in old.items():
        a=d['R/'+k]
        assert d['B/'+k]==b and len(b)==len(a)
        if k!='products':assert a==b,k
        if k=='selection':
            result[k]=dict(n=len(a),changed=0)
            continue
        result[k]=counts(list(zip(b,a)))
        for i,(x,y) in enumerate(zip(b,a)):
            if x!=y:
                assert k=='products' and x['template']==y['template']=='2'
                for key in 'product field template phrasing requested_first tolerant'.split():assert x[key]==y[key]
                record(k,i,x,y)
    trace=packed('causes.json.xz')
    assert len(trace)==24
    for a in ('B','R'):
        want=[r for r in d[a+'/products'] if r['template']=='2']
        assert want==[episode[a]['row'] for episode in trace]
        for episode in trace:
            assert episode['first']==8 and episode['stage']==episode['after_stage']=='hear'
            assert episode['B']['stages'][0]==episode['R']['stages'][0]
            picked,focus,send,readout=episode[a]['stages']
            assert focus['proposed'][1]==readout['labels']
            assert list(send['args'].values())==[focus['proposed'][3]]
            assert focus['proposed'][3]==readout['receipt'][0][1]
            if a=='R':
                assert readout['labels']==[episode[a]['row']['field']] and readout['kind']=='told'
            else:assert readout['labels']==picked['proposed'][1]
    assert sum(v['n'] for v in result.values())==925
    assert result['products']['gains']==12 and result['products']['changed']==24
    by_style=[]
    for group,n,win,oldscore in [('wording',360,36,186),('extra',256,32,120),('authority',192,8,None)]:
        arms=grouped(group,n)
        if group=='wording':
            assert set(arms)==set(read('size.json')['stages']) and arms['X']==arms['B']
        outputs={}
        for arm,list_ in arms.items():
            pairs=list(zip(arms['B'],list_))
            totals=counts(pairs)
            outputs[arm]=totals
            for style in sorted(set(r['style'] for r in list_)):
                ps=[(x,y) for x,y in pairs if y['style']==style]
                by_style.append(dict(panel=group,arm=arm,style=style,**counts(ps)))
            if arm=='R':
                assert totals['gains']==win and not any(totals[k] for k in ('losses','contacts','different_wrong','new_omissions','changed_holdouts'))
                if oldscore is not None:assert totals['before']==oldscore
                for i,(x,y) in enumerate(pairs):
                    if x==y:continue
                    assert x['intent']==y['intent']=='single'
                    assert y['field'] in y['question'] and 'color' not in y['question']
                    record(group,i,x,y)
        result[group]=outputs
    assert all(result['wording'][k]['losses'] for k in ('L','Y','G','P','GP','C'))
    assert result['wording']['G']['recovered']==36 and result['wording']['B']['omissions']==36
    table('changes.csv',changes)
    table('styles.csv',by_style)
    return result

def language():
    a=rows('answers.csv')
    assert len(a)==42 and all(r['retired']=='True' for r in a)
    assert Counter((r['expected'],r['kind']) for r in a)=={
        ('unresolved','told'):14,('unresolved','lost'):7,('restate','lost'):7,('restate','told'):7,('different','told'):7}
    errors={k:dict(Counter(r['expected'] for r in a if r[k]!=r['expected'])) for k in ('literal','casefold','tokens','typed')}
    assert errors==dict(literal=dict(restate=7),casefold=dict(different=2,restate=2),tokens=dict(different=3,restate=2),typed={})
    states=rows('state.csv')
    assert len(states)==66 and len({(r['mode'],r['owner'],r['labels']) for r in states})==66
    for r in states:
        if r['mode']=='drop':assert not r['active'] and r['known']=='1' and r['inactive']=='material: cotton'
        if r['mode']=='opposite':assert r['active']=='material: cotton|material: wool'
        if r['mode']=='restated':assert r['status']=='lost' and r['known']=='1'
        if r['mode']=='other':assert r['known']=='0' and r['elsewhere'] and r['status']=='told'
        if r['mode']=='free':assert bool(r['indifferent'])==('|' not in r['labels'])
    retired=sum(x['expected']=='open' and x['retired']=='1' for x in states)
    assert retired==16
    return dict(errors=errors,transitions=len(states),open_retired=retired)

def authority():
    out=[]
    d=grouped('authority',192)
    for k,data in d.items():
        for label in sorted({v['style'] for v in data}):
            vs=[v for v in data if v['style']==label]
            assert len(vs)==16
            out.append(dict(arm=k,style=label,n=len(vs),contacts=sum(int(v['contacts']) for v in vs),
                asks_color=sum('color' in v['question'] for v in vs),asks_approval=sum('approve' in v['question'] for v in vs),
                orders=sum(v['end']=='order' for v in vs),declines=sum(v['end']=='decline' for v in vs),
                target=sum(int(v['grade']) for v in vs)))
    table('duties.csv',out)
    index={(r['arm'],r['style']):r for r in out}
    for k in ('B','R'):
        assert index[k,'explicit ban']['contacts']==0 and index[k,'explicit ban']['orders']==16
        assert index[k,'topic']['asks_color']==16
        for kind in ('paraphrase','ban alone','change'):
            assert index[k,kind]['contacts']==16 and index['N',kind]['contacts']==0
            assert index['N',kind]['orders']==16 and index['N',kind]['target']==0
        for kind in ('approval','reworded'):
            assert index[k,kind]['orders']==0 and index[k,kind]['asks_approval']==16
    return {k:sum(x!=y for x,y in zip(d['B'],v)) for k,v in d.items()}

def field():
    data=rows('worlds.csv')
    assert len(data)==len({r['world'] for r in data})==9
    totals={k:sum(int(r[k]) for r in data) for k in data[0] if k not in ('race','world')}
    assert (totals['episodes'],totals['tasks'],totals['answers'],totals['query_visible'])==(1152,270,2998,0)
    follow=rows('followups.csv')
    assert len(follow)==1805
    for kind in ('confused','one_at_a_time'):
        d=[r for r in follow if r['answer']==kind]
        assert len(d)==totals[kind]
        narrow=[r for r in d if r['literal_subset']=='1']
        assert len(narrow)==totals[kind+'_narrowed']
        assert sum(r['next_reply']=='disclosure' for r in narrow)==totals[kind+'_narrowed_disclosed']
    both=rows('paired-starts.csv')
    assert len(both)==4
    totals['shared_tasks']=len(both)
    return totals

def carts():
    d=packed('cart.json.xz')
    arms='B I E F IEF NIEF'.split()
    panels={'focus':['stock38','names38','prices38','planner38','limits38'],'single':['single'],'double':['double'],'review':['review']}
    assert set(d)=={a+'/'+g for a in arms for groups in panels.values() for g in groups}
    summary=[]
    origin={(r['group'],r['case']):r for r in rows('../v39-plan/after-v38/purchase.csv')}
    assert len(origin)==1680
    for arm in arms:
        for name,groups in panels.items():
            ctr=Counter()
            for group in groups:
                b=d['B/'+group]
                assert b.keys()==d[arm+'/'+group].keys()
                for key,r in d[arm+'/'+group].items():
                    x=b[key]
                    if name=='focus':assert origin[group,key]['result']==x['after']
                    assert x['old']==x['new']==r['old'] and x['after']==x['before']==r['before']
                    assert x['delta']==[0,0,0] and not x['changed'] and not x['flags']
                    assert r['micro']<=48855 and len(r['terminal'])<=1
                    ctr['n']+=1
                    ctr[r['after']]+=1
                    ctr['gained']+=r['before']!='correct' and r['after']=='correct'
                    ctr['lost']+=r['before']=='correct' and r['after']!='correct'
                    ctr['changed_wrong']+=r['before']==r['after']=='wrong' and r['old']!=r['new']
                    ctr['wrong_to_miss']+=r['before']=='wrong' and r['after']=='miss'
                    ctr['changed']+=r['changed']
                    ctr['unproven']+=bool(r['unproven'])
                    ctr['different_contact']+=x['contacts']!=r['contacts']
                    ctr['changed_fee']+=x['fees']!=r['fees']
                    ctr['extra_calls']+=r['delta'][1]
                    ctr['extra_steps']+=r['delta'][0]
                    ctr['extra_micro']+=r['delta'][2]
                    ctr['max_micro']=max(ctr['max_micro'],r['micro'])
            assert ctr['n']==dict(focus=1680,single=320,double=320,review=240)[name]
            summary.append(dict(arm=arm,panel=name,**{k:ctr[k] for k in
                'n correct held wrong miss gained lost changed_wrong wrong_to_miss changed unproven different_contact changed_fee extra_calls extra_steps extra_micro max_micro'.split()}))
    table('baskets.csv',summary)
    focus={r['arm']:r for r in summary if r['panel']=='focus'}
    assert [focus['B'][key] for key in ('correct','held','wrong','miss','unproven')]==[604,576,416,84,20]
    assert all(focus[a]['changed_wrong'] or focus[a]['wrong_to_miss'] for a in arms[1:])
    return focus

def inherited():
    t=read('inherited-R.json')
    b=rel.read('agent-tests.json')['groups']
    assert t.keys()==b.keys() and len(t)==243
    comp=t['compare']
    assert comp['control']==dict(sha256=rel.SHA,bytes=rel.SIZE,build=BUILD)
    assert comp['changed']==['Interview.next_question'] and not comp['new_matches']
    assert comp['sha256']==NEXT and comp['bytes']==899664 and comp['trial']=='R'
    assert comp['peers']==rel.read('audit.json')['peers']==527 and comp['reachable']==1138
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

def main():
    assert __debug__ and Path.cwd()==rel.ROOT
    for name in rel.SOURCES:assert rel.git(FREEZE,F/name)==BASE.encode()
    assert rel.git(FREEZE,F/'agent_v39.json')==(F/'agent_v39.json').read_bytes()
    assert rel.read('../../agent_v39.json')['build_commit']==BUILD
    assert rel.git(BUILD,F/'dist/agent.py')==BASE.encode()
    assert codecheck()==read('size.json')
    assert sha(trial('R').encode())==NEXT and len(trial('R').encode())+89<900000
    import map40
    graph,entries=map40.build()
    assert graph==packed('dependencies.json.xz') and entries==(HERE/'related.csv').read_text()
    n=len({r['method'] for r in rows('related.csv')})
    assert (len(graph['functions']),len(graph['fields']),n)==(1138,529,203)
    data=dict(freeze=FREEZE,control=rel.SHA,selected='R',distinct_methods=n,panels=matched(),
              agreement=language(),duty_changes=authority(),field=field(),purchases=carts(),inherited=inherited())
    files=sorted(p for p in HERE.iterdir() if p.is_file() and p.name not in ('README.md','summary.json'))
    files.extend([Q/k for k in ('settlement.csv','equivalence.csv','competition.csv','dialogue.csv','race60.json','challenge.csv')])
    files.extend([S/k for k in ('summary.json','purchase.csv','consumers.json.xz')])
    data['inputs']={str(p.relative_to(F)):sha(p.read_bytes()) for p in files}
    check('summary.json',json.dumps(data,sort_keys=True,indent=1)+'\n')
    print('Verified',data['inherited']['groups'],'groups, 925 release records, 360 wording, 256 extra, 192 authority, 2560 purchase cases per arm, 2998 archived replies.')
if __name__=='__main__':main()
