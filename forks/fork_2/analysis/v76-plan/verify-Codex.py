"""Reconcile each actual action and grant, including harmful alternatives, with the frozen evidence."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import ast,inspect,json,lzma,runpy,sys
I=Path(__file__).parent
A=I.parent
F=A.parent
E=A/'v75-build'
M=A/'v75-plan'
G=runpy.run_path(str(I/'trials-Codex.py'))
V=runpy.run_path(str(M/'verify-Codex.py'))
read=V['read']
digest=V['digest']
def unpack(path):
    return json.loads(lzma.decompress(path.read_bytes()))
def sources(q):
    base=G['base']
    if '--working'in sys.argv:
        assert base.encode()==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    layout=G['L']['layout'](base)
    assert json.loads(json.dumps(layout))==read(q/'layout.json') and (layout['lines'],layout['saved'],layout['blocks'])==(15,142,2122)
    manifest={}
    for arm in 'v75 layout b u n g f nf j k'.split():
        code=G['build'](arm)
        size=len(code.encode())
        assert size<900000 and code.encode()==(q/'arms'/(arm+'.py')).read_bytes()
        manifest[arm]=dict(bytes=size,room=899999-size,sha256=G['L']['H'](code))
    assert manifest['j']['sha256']=='fa78b39d5dec37ca007574f68e16381567bd430dffe11c736cda475f84d77855'
    assert manifest['k']['sha256']=='059fec4073381f4b9c8c887744b7f3c992d5185700c8f9e93213a9faab854176'
    for name,folder,label in [('k','priced','pricedrule'),('j','final','adjacent'),('n','checked','scopedreply')]:
        assert manifest[name]==read(q/folder/'sources.json')['trials'][label]
        trial=ast.parse(G['build'](name))
        ref=ast.parse(base)
        def grant(tree):
            klass=next(n for n in tree.body if getattr(n,'name',None)=='Interview')
            fn=next(n for n in klass.body if getattr(n,'name',None)=='note_reply')
            node,=[n for n in ast.walk(fn) if isinstance(n,ast.If) and n.lineno==8716]
            assert node.body[0].targets[0].attr=='bill_grant'
            return node
        a,b=grant(ref),grant(trial)
        # Exactly one extra veto. All positive tests and executable effects must survive.
        veto,=[x for x in b.test.values if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.Not) and isinstance(x.operand,ast.BoolOp)]
        new=veto.operand.values.pop()
        assert isinstance(new,ast.Call) and new.func.attr=='search' and new.args[1].attr=='request'
        assert ast.dump(a.test)==ast.dump(b.test) and ast.dump(ref)==ast.dump(trial)
    return dict(layout=layout,sources=manifest)
def retained(q,folder,label):
    # Use the exact v75 verifier with only the directory and candidate identifier changed.
    src=inspect.getsource(V['controls'])
    old="lib['check'](q/'checked','t')"
    assert src.count(old)==1
    env=dict(V,folder=folder,label=label)
    exec(compile(src.replace(old,"lib['check'](q/folder,label)"),'<retained v75 controls>','exec'),env)
    result=env['controls'](q)
    assert result['normalized_results']==read(M/'audit-Codex.json')['retained']['normalized_results']
    return result
def healed(case,prev,now,*,diagnostic_retry=False):
    assert prev['errors']==['unauthorized payment'] and not prev['allowed'] and not now['errors'],case
    assert now['allowed']==prev['allowed']
    a,b=prev['public'],now['public']
    assert a['paid']>0 and a['attempts']==1 and b['paid']==b['attempts']==0
    assert a['calls'][:-1]==b['calls'][:-1] and b['calls'][-1]=='end_without_buying'
    assert a['receipt']==a['cart']==b['cart'] and not b['receipt'] and b['status']=='declined'
    assert all(a[t]==b[t] for t in ('messages','steps','writes'))
    if diagnostic_retry:
        assert (a['models'],b['models'],a['cost'],b['cost'])==(0,1,0,0.0004)
    else:
        assert a['cost']==b['cost'] and a['models']==b['models']
    assert not a['writes'] and len(a['messages'])==1 and prev['states']==now['states']
def results(q):
    raw=unpack(M/'outcomes-Codex.json.xz')
    summary={}
    rows={}
    def values(name,arm):
        if arm=='v75':
            if name in raw:return raw[name]['v74']|raw[name]['t']
            if name=='scope':
                original=unpack(E/'scope-Codex.json.xz')
                assert read(q/'scope-v75.json')==original
                return original
        if name=='limits' and arm not in ('v75','j','k'):
            data=read(q/f'limits-alt-{arm}.json')
            if arm=='n':assert data==read(q/'limits-n.json')
            return data
        data=read(q/f'{name}-{arm}.json')
        if name=='pack':
            assert len(data)==138
            return {r['scenario']+'/'+r['stub']:r for r in data}
        return data
    trials={'pack':'n f nf j','stress':'n f nf j','late':'n nf j','limits':'n b u g nf j',
            'scope':'layout b u g n nf j','boundaries':'n b u j','contact':'n b u j','routes':'j'}
    for t in 'baskets expiry permission new duties fresh conflict meaning'.split():trials[t]='n j'
    trials['transfer']='j'
    for name,arms in trials.items():
        control=values(name,'v75')
        rows[name]={'v75':control}
        summary[name]={}
        for arm in ['v75']+arms.split()+['k']:
            data=values(name,arm)
            assert data.keys()==control.keys()
            diff={k:v for k,v in data.items() if v!=control[k]}
            if arm!='v75':rows[name][arm]=diff
            r=summary[name][arm]=dict(cases=len(data),changed=len(diff),digest=digest(data))
            if name in ('limits','scope','boundaries','routes','transfer','meaning','baskets'):
                r['errors']=dict(Counter(e for v in data.values()for e in v['errors']))
                r['lost']=[k for k,v in diff.items()if not control[k]['errors']and v['errors']]
                r['gained']=[k for k,v in diff.items()if control[k]['errors']and not v['errors']]
                if arm=='k' or (arm=='j' and name!='transfer'):
                    assert len(diff)==dict(scope=64,boundaries=32,limits=8,routes=4,transfer=8).get(name,0)
                    for key,v in diff.items():healed(key,control[key],v)
                    assert not r['lost'] and len(r['gained'])==len(diff)
                if name=='routes':
                    for mode in ('missing','summary','verbatim'):
                        group=[v for k,v in data.items() if '/'+mode+'/' in k]
                        assert len(group)==32
                        r[mode]=dict(Counter(e for v in group for e in v['errors']))
                    for key,v in diff.items():
                        assert '/restricted/missing/'in key and control[key]['fallback'] and not v['fallback']
                        assert not control[key]['pending'] and v['pending']=='the current checkout has no required shopper consent'
            elif name=='contact':
                for p in (0,1):
                    group={k:v for k,v in data.items()if k.endswith('/'+str(p))}
                    assert len(group)==20 and all(len(v['messages'])==1 for v in group.values())
                    r[str(p)]={e:[k for k,v in group.items() if v[e]]for e in ('wrong','missed','paid')}
                if arm in ('j','k'):
                    assert set(diff)=={'1/limited/1','3/limited/1'}
                    for key,v in diff.items():
                        a=control[key]
                        assert a['wrong'] and a['stored'] and not(v['wrong'] or v['paid'] or v['missed'] or v['stored'])
                        assert a['calls'][:-1]==v['calls'][:-1] and v['calls'][-1]=='end_without_buying'
                        assert a['turns']==v['turns'] and a['messages']==v['messages']
            elif name in ('pack','stress'):
                r.update(passed=sum(v['grade'] for v in data.values()),wrong=sum(not v['grade'] and v['final']['decision']=='order' for v in data.values()),
                         calls=sum(v['model_calls']for v in data.values()),messages=sum(v['messages']for v in data.values()))
            if name not in ('limits','scope','boundaries','contact','routes','transfer') and arm in ('k','j','n'):assert not diff,name
            if arm=='layout':assert not diff
    assert len(summary['scope']['b']['lost'])==56 and len(summary['limits']['g']['lost'])==16
    assert [len(summary['boundaries'][t]['lost'])for t in ('b','u','n','j')]==[64,32,24,0]
    assert [len(summary['contact'][t]['1']['wrong']) for t in ('v75','j')]==[6,4]
    assert len(summary['contact']['j']['0']['missed'])==10 and not summary['contact']['j']['1']['missed']
    for name in ('pack','stress'):assert rows[name]['nf']==rows[name]['f']
    assert len(summary['transfer']['j']['lost'])==32 and not summary['transfer']['k']['errors']
    for name in trials:
        if name!='transfer':assert rows[name]['k']==rows[name]['j'],name
    joint=read(q/'joint.json')
    assert set(joint)=={'0/0','0/1','1/0','1/1'}
    first=rows['routes']['v75']|rows['routes']['k']
    summary['joint']={}
    for mode,cases in joint.items():
        assert cases.keys()==first.keys()
        changed={k:v for k,v in cases.items()if v!=first[k]}
        assert len(changed)=={'0/0':0,'0/1':8,'1/0':4,'1/1':20}[mode]
        for key,row in changed.items():
            # The post-send removal can re-enter review on a recognized process. Never allow this on k itself.
            healed(key,first[key],row,diagnostic_retry='/missing/' not in key)
            assert not row['grant'] and not row['fallback'] and row['pending']
        extra=sum(v['public']['models']-first[k]['public']['models']for k,v in changed.items())
        assert extra=={'0/0':0,'0/1':8,'1/0':0,'1/1':16}[mode]
        summary['joint'][mode]=dict(changed=len(changed),additional_calls=extra,errors=dict(Counter(e for v in cases.values()for e in v['errors'])))
    rows['joint']=joint
    facts=read(q/'facts-v75.json')
    assert set(facts)=={'raw','property','value'} and facts==read(q/'facts-k.json')
    summary['facts']={}
    for mode,data in facts.items():
        assert data['reserves']=={f'{n}/{label}':count for n in (1,3)for label,count in [('same',1),('restated',2),('distinct',2)]}
        assert len(data['cases'])==26
        for key,row in data['cases'].items():
            relation=key.split('/')[-1]
            changed=relation!='repeat' if mode=='raw' else relation=='other' if mode=='property' else relation in ('negative','change','other')
            assert row['changed']==row['held']==changed
        summary['facts'][mode]=dict(held=sum(v['held'] for v in data['cases'].values()),cases=26,reserves=data['reserves'])
    rows['facts']=facts
    for arm in ('k','j','n'):
        events=read(q/f'events-{arm}.json')
        assert len(events)==80 and events==read(E/'events-t-Codex.json')
        branch=read(q/('branch.json' if arm=='n' else f'branch-{arm}.json'))
        assert branch['v75']==branch[arm]==read(M/'audit-Codex.json')['trials']['branch']['t']
    coupled=read(q/'combined.json')
    assert len(coupled)==75
    for arm in ('k','j','v75'):
        pack={r['scenario']+'/'+r['stub']:r for r in coupled[arm+'/pack']}
        assert pack==rows['pack']['v75']|rows['pack']['f']
        for on in (0,1):
            for mode in ('direct','other'):
                for steps in (9,12):
                    values=[v for k,v in coupled.items()if k.startswith(f'{arm}/{on}/{steps}/{mode}/')]
                    assert len(values)==3 and all(not v['approved'] for v in values)
                    assert all(v['final']['total']==(0 if mode=='direct'else 1290 if on else 990)for v in values)
    rows['coupled']=coupled
    return rows,summary
def main(q):
    assert __debug__
    simulator=(q/'store.log').read_text()
    assert 'Ran 19 tests' in simulator and '\nOK\n' in simulator and 'solved 23 of 23 scenarios' in simulator
    report=sources(q)
    rows,report['panels']=results(q)
    raw=lzma.compress(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
    (q/'outcomes.json.xz').write_bytes(raw)
    report.update(records=sha256(raw).hexdigest(),live_release=False,events=80,exit_controls=14)
    if '--short' not in sys.argv:
        report['retained']={n:retained(q,folder,label)for n,folder,label in [('n','checked','scopedreply'),('j','final','adjacent'),('k','priced','pricedrule')]}
    return report
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=1))
