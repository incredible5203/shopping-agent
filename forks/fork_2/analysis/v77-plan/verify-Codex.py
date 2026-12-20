"""Rebuild source fingerprints, compare individual decisions and audit the full held-back controls."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import ast,sys,runpy,lzma,json
P=Path(__file__).parent
A=P.parent
F=A.parent
I=A/'v76-plan'
B=A/'v76-build'
G=runpy.run_path(str(P/'trials-Codex.py'))
R=runpy.run_path(str(P/'retention-Codex.py'))
V=R['V']
read,digest,unpack=V['read'],V['digest'],V['unpack']
diff=runpy.run_path(str(P/'measure-Codex.py'))['diff']
freeze=read(B/'validation-Codex.json')
prior=unpack(I/'outcomes-Codex.json.xz')
arms='v76 layout spaces shared both cached bounded flag answered'.split()
def programs(q):
    if '--working'in sys.argv:
        assert G['base'].encode()==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    layout=read(q/'layout.json')
    assert layout==G['proof']() and (layout['saved'],layout['objects'])==(520,2122)
    manifest=read(q/'sources.json')['trials']
    result={}
    for arm in arms+['property','fact','v73']:
        raw=G['build'](arm).encode()
        assert len(raw)<900000 and raw==(q/'arms'/(arm+'.py')).read_bytes()
        result[arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha256(raw).hexdigest())
        assert result[arm]==manifest[arm]
    assert result['answered']['sha256']=='c4241f9a9baba061cef1c129e24ca4df9448d059cdcff6955de5ef85e0b50ec3'
    # Restore exactly the two touched AST expressions. Reject any other executable change.
    base,trial=[ast.parse(G['build'](name))for name in ('v76','answered')]
    def nodes(tree):
        fn=next(m for n in tree.body if getattr(n,'name',None)=='Interview'for m in n.body if getattr(m,'name',None)=='note_reply')
        a,=[v for v in ast.walk(fn)if isinstance(v,ast.If) and v.lineno==8716]
        b,=[v for v in ast.walk(fn)if isinstance(v,ast.Assign) and v.lineno==8980]
        return a,b
    a,b=nodes(base)
    x,y=nodes(trial)
    assert ast.dump(a.body[0])==ast.dump(x.body[0]) and a.body[0].targets[0].attr=='bill_grant'
    assert isinstance(x.test.values[0].operand,ast.NamedExpr) and x.test.values[0].operand.target.id=='limited'
    x.test=a.test
    assert y.targets[0].attr=='checkout_permission'
    guard=y.value.elts[1].values.pop()
    assert isinstance(guard,ast.UnaryOp) and isinstance(guard.op,ast.Not) and guard.operand.values[0].id=='limited'
    assert ast.dump(base)==ast.dump(trial)
    return dict(layout=layout,sources=result)
def equal_archive(q,arm):
    result={}
    for name in 'pack stress late limits scope boundaries contact baskets expiry permission new duties fresh conflict meaning transfer events'.split():
        rows=read(q/f'{name}-{arm}.json')
        assert digest(rows)==freeze['paired'][name],(arm,name)
        if name!='events':
            old=prior[name]['v75']|prior[name]['k']
            actual=rows if name!='pack' else {r['scenario']+'/'+r['stub']:r for r in rows}
            assert actual==old
        result[name]=dict(cases=len(rows),digest=digest(rows))
    branches=read(q/f'branch-{arm}.json')
    assert branches[arm]==branches['v76']==read(A/'v75-plan/audit-Codex.json')['trials']['branch']['t']
    result['branch']=dict(cases=len(branches[arm]),digest=digest(branches[arm]))
    combined=read(q/f'combined-{arm}.json')
    old={arm+k[1:]:v for k,v in prior['coupled'].items()if k.startswith('k/')}
    assert len(combined)==25 and combined==old
    result['combined']=dict(cases=len(combined),digest=digest({k.split('/',1)[1]:v for k,v in combined.items()}))
    return result
def healed(k,a,b):
    assert not a['allowed'] and a['errors']==['unauthorized payment'] and not b['errors']and not b['allowed'],k
    x,y=a['public'],b['public']
    assert x['attempts']==1 and x['paid']>0 and y['attempts']==y['paid']==0
    assert x['receipt']==x['cart']==y['cart']and not y['receipt']
    assert y['calls'][-1]=='end_without_buying'and x['calls'][:-1]==y['calls'][:-1]
    assert y['status']=='declined' and not y['writes']and a['states']==b['states']
    assert all(x[t]==y[t]for t in ('steps','messages','models','cost','writes')),k
def dispatch(q,rows):
    report={}
    for topic,total,gain in [('routes',96,20),('optics',160,8),('conversations',160,32),('refresh',24,8)]:
        choices=arms if topic!='refresh'else 'v76 spaces bounded answered'.split()
        data={arm:read(q/f'{topic}-{arm}.json') for arm in choices}
        ref=data['v76']
        assert len(ref)==total
        if topic=='routes':assert ref==prior['routes']['v75']|prior['routes']['k'] and digest(ref)==freeze['paired']['routes']
        if topic=='optics':assert ref==unpack(B/'optics-Codex.json.xz')['directrule']
        rows[topic]={'v76':ref}
        report[topic]={}
        for arm,trial in data.items():
            r=report[topic][arm]=diff(ref,trial)
            r['digest']=digest(trial)
            r['valid']=sum(v['allowed']and bool(v['public']['paid'])for v in trial.values())
            assert all(a['allowed']==trial[k]['allowed']for k,a in ref.items())
            if arm!='v76':rows[topic][arm]={k:v for k,v in trial.items()if v!=ref[k]}
            if arm=='layout':assert ref==trial
            if arm=='answered':
                assert not(r['new']or r['losses']or r['more']) and len(r['gains'])==gain,(topic,r)
                assert set(r['actual_changes'])==set(r['gains'])
                for k in r['gains']:healed(k,ref[k],trial[k])
            if arm=='both' and topic=='conversations':
                assert len(r['losses'])==4 and all(k.endswith('/amendment')for k in r['losses'])
            if arm=='bounded'and topic=='refresh':
                assert len(r['more'])==4 and all(k.endswith('/read')for k in r['more'])
    assert len(report['routes']['both']['more'])==16
    return report
def interventions(q,rows):
    for topic,selection in [('cache','v76 bounded answered'),('facts','v76 property fact bounded answered'),
                             ('revisions','v76 property fact bounded answered'),('edits','v76 bounded answered'),
                             ('lifecycle','v76 answered')]:
        rows[topic]={arm:read(q/f'{topic}-{arm}.json') for arm in selection.split()}
    cache=rows['cache']
    for k,v in cache['answered'].items():
        a=cache['v76'][k]
        assert v['asks']==a['asks'] and v['go']==a['go'] and not v['cached']
        case=k.split('/')[1]
        if case in ('event','notice','another','other','wrong total'):assert v==a
        else:assert not v['grant'] and a['grant']
        b=cache['bounded'][k]
        if case in ('quantity','turn','revision'):assert b['cached']and not b['matched']and b['asks']==['gate']
        if case in ('same','prefilled'):assert b['matched']and not b['go']
    exact=rows['facts']
    readd=rows['revisions']
    assert exact['v76']==prior['facts']['raw']==exact['bounded']==exact['answered']
    assert readd['v76']==readd['bounded']==readd['answered']
    reported={}
    for arm in exact:
        facts=exact[arm]['cases']
        assert len(facts)==26 and len(readd[arm])==13
        assert exact[arm]['reserves']==exact['v76']['reserves']
        held=sum(v['held']for v in facts.values())
        lost=[k for k,v in readd[arm].items()if not v['held']]
        assert (held,len(lost))==dict(property=(2,12),fact=(10,8)).get(arm,(22,2))
        reported[arm]=dict(held=held,lost_after_drop=lost)
    assert rows['lifecycle']['v76']==rows['lifecycle']['answered']
    life={}
    for mode,cases in rows['lifecycle']['v76'].items():
        assert len(cases)==48
        life[mode]={s:sum(v['right']for k,v in cases.items()if k.split('/')[2]==s)for s in ('active','fresh','stale')}
    assert life['source']==dict(active=16,fresh=16,stale=16)
    edits=rows['edits']['v76']
    assert edits==rows['edits']['bounded']==rows['edits']['answered']
    report={k:diff(edits['control'],data)for k,data in edits.items()}
    for name,lost in [('carry',16),('keywords',8),('scope',0)]:
        r=report[name]
        assert (r['cases'],len(r['gains']),len(r['losses']))==(176,24,lost)
        assert not r['more']
    assert report['scope']['errors']=={'unauthorized payment':16}
    assert set(report['scope']['actual_changes'])==set(report['scope']['gains'])
    return dict(edits=report,facts=reported,reserves=exact['v76']['reserves'],lifecycle=life,cache=digest(cache))
def main(q):
    assert __debug__
    rows={}
    report=programs(q)
    report['dispatch']=dispatch(q,rows)
    report.update(interventions(q,rows))
    report['inherited']=equal_archive(q,'bounded')
    assert report['inherited']==equal_archive(q,'answered')
    report['frozen_records']=freeze['reproduced']
    assert sha256((I/'outcomes-Codex.json.xz').read_bytes()).hexdigest()==freeze['reproduced']
    compressed=lzma.compress(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
    (q/'outcomes-Codex.json.xz').write_bytes(compressed)
    report['records']=sha256(compressed).hexdigest()
    report.update(selected='answered',release=False)
    if '--panels' not in sys.argv:
        report['retained']={arm:R['check'](q,arm)for arm in ('bounded','answered')}
    return report
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1])),indent=1,sort_keys=True))
