"""Verify the frozen baseline, approved bytes and independent physical v25 comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, SOURCE, plan, v
from physical import jobs

PLANNED=builder.PLANNED


def read(name,root=HERE):
    return json.loads((root/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def expected(name):
    return builder.expected(name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(row,**expected):
    for k,item in expected.items():
        assert row[k]==item,(k,row[k],item)


def identity():
    assert __debug__ and plan.ARM=='SPAGDBYKRNQHT'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v24.py','agent_v24.json','dist/gate-v24.json','agent_v23.py','agent_v23.json','dist/gate-v23.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=read('out/verified',v.HERE)
    assert v.c.git(PLANNED,'analysis/v25-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['files'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v25-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['frozen'],freeze=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['identity'],**builder.INFO)
    g=plan.graph()
    assert json.loads(json.dumps(g,default=sorted))==expected('anatomy25')
    check(g,unchanged=1220,introduced_state=[],changed=approved['frozen']['changed'],added=[])
    check(g['after'],**builder.INFO)
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=894334,artifact_bytes=894334,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=read('out/gate-'+plan.ARM,v.HERE)
    assert gate['compared']>=trial['compared']>=430 and gate['similarity']
    static=out('originality-source')
    assert static==out('originality-distribution')
    check(static,sha256=builder.PIN,bytes=894334,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=120 and static['team']['distinct_peer_hashes']>=104
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1378,1378]
    assert v.c.info(FILES['source'].read_text())==builder.INFO
    return dict(distinct_peers=static['team']['distinct_peer_hashes'],**builder.INFO,source_commit=SOURCE,plan_commit=PLANNED,plan_hash=plan.PIN,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'],changed=g['changed'],added=g['added'])


def retained():
    reference=expected(plan.ARM)
    times={}
    for key in ('panels','prefixes','matrix','interactions','decisions'):
        left,right=[out(label)['checks'][key] for label in FILES]
        assert left==right and left['equal_except_verified_file_identity']
        assert len(bytes.fromhex(left['comparison_digest']))==32
        reference['checks'][key]['comparison_digest']=left['comparison_digest']
    for label,path in FILES.items():
        row=out(label)
        limits=row['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms']<=20
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']
        assert limits['results']==reference['checks']['limits']['results']
        row['checks']['limits']=reference['checks']['limits']
        assert row==dict(reference,label=label)
        assert out('history-'+label)==expected('history-'+plan.ARM)
        table=out('panels-'+label)
        assert set(table)==set(dict(jobs(''))) and len(table)==80
        for op,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=op)
            assert record['lookups']['text' if op=='anatomy25' else 'physical']>0
            if op!='kept-timing':
                ref=expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=table['kept-timing']['result']
        check(timing,baseline=v.PIN,sha256=builder.PIN,needs_review=False,cases=21,digests=expected('kept-timing')['result']['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],limits=limits['median_ms'])
    suites=reference['checks']
    check(suites['panels']['totals'],observations=523,graded=511,correct=504,valid_orders=211,
          prohibited_orders=0,requests=2367)
    assert len(suites['panels']['unchanged_suites'])==9
    check(suites['matrix'],variants=37)
    check(suites['interactions'],variants=4)
    check(suites['trace'],cases=27,post_attempt=16,equivalent=True)
    reach=expected('paths25')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    return dict(panels_per_file=len(table),times_ms=times,history=reach['summary'],
                totals=suites['panels']['totals'],trace=suites['trace'])


def planned():
    ref=read('out/verified',v.HERE)
    results={}
    for name,pair in ref['panels'].items():
        panel=expected(name)
        assert panel[plan.ARM]['totals']==pair['after'] and panel['base']['totals']==pair['before']
        t=pair['after']
        check(t,added=0,lost=0,new_open=0,ungraded=0,extra=3 if name=='words' else 0)
        assert t['false_message']<=pair['before']['false_message']
        results[name]=t
    assert len(results)==32
    check(expected('overlap25')[plan.ARM]['totals'],allowed=41,lost=0,risks=4)
    for k in ('closure15','reserve15'):
        assert not expected('final-preserve')[k][plan.ARM]['delta']
    return results


def independent():
    import independent25 as fresh
    results={}
    for name,unit in fresh.UNITS.items():
        data=out('new-'+name)
        base,after=data['base'],data['source']
        assert after==data['distribution'] and after['sha256']==builder.PIN and base['sha256']==v.PIN
        assert data['unit']['sha256']==v.c.info(v.variant(unit))['sha256']
        assert data['unit']['rows']==after['rows']
        first,last=base['rows'],after['rows']
        assert first.keys()==last.keys()
        for row in data.values():
            assert row['totals']==fresh.p.compare(row['rows'],first)['totals']
        check(after['totals'],lost=0,added=0,new_open=0,ungraded=0,bad_rewrite=0,extra=0)
        for k,r in last.items():
            prev=first[k]
            assert not (prev['valid'] and not r['valid'] or not prev['wrong'] and r['wrong'])
            assert r['done']==prev['done'] and r['calls']<=prev['calls']
            if 'usd' in r:assert r['usd']<=prev['usd']
            if r.get('false_message'):assert prev['false_message']
            if name=='payments':assert r['wire'][:3]==prev['wire'][:3]
        results[name]=dict(v24=base['totals'],v25=after['totals'])
    assert {k:(r['v24']['valid'],r['v24']['wrong'],r['v25']['valid'],r['v25']['wrong']) for k,r in results.items()}=={
        'materials':(17,24,35,6),'questions':(40,88,40,28),'offers':(12,10,12,4),
        'payments':(85,72,85,40),'consent':(6,0,6,0)}
    for k,n in [('duties',72),('opening',52),('owners',36)]:
        data=out('new-'+k)
        before,after=data['base'],data['source']
        assert after==data['distribution'] and after['sha256']==builder.PIN and before['sha256']==v.PIN
        assert after['rows']==before['rows'] and len(after['rows'])==n
        if k=='owners':
            assert not any(x['consent'] for x in after['rows'].values())
            results[k]=dict(n=n,edited=sum(x['edited'] for x in after['rows'].values()))
        else:
            assert after['totals']==before['totals']==fresh.p.compare(after['rows'],before['rows'])['totals']
            check(after['totals'],valid=9 if k=='duties' else 23,wrong=36 if k=='duties' else 4)
            results[k]=dict(v24=before['totals'],v25=after['totals'])
            if k=='duties':
                for key,r in after['rows'].items():
                    dual,slots,limit,answer=key.split('/')
                    assert r['wrong']==(answer in ('mixed','stale'))
                    assert r['done']!=(dual=='True' and answer=='wait')
                    assert r['contacts']<=int(slots)
    auth=out('new-authorization')
    assert auth['source']==auth['distribution']==dict(auth['base'],sha256=builder.PIN)
    assert auth['base']['sha256']==v.PIN
    rows=auth['source']['rows']
    assert fresh.p.compare(rows,rows)['totals']==auth['source']['totals']
    check(auth['source']['totals'],n=96,done=96,valid=18,wrong=12,calls=748)
    for k,row in rows.items():
        prompt,answer,limit=k.split('/')
        assert row['wrong']==(prompt!='rewrite' and answer in ('stale','conflict','mixed'))
        assert row['trace'][0]['bound']==(prompt=='rewrite')
        if prompt=='asked':
            assert row['wire'][:2]==rows['rewrite/'+answer+'/'+limit]['wire'][:2]
        if answer in ('stale','conflict','mixed'):
            assert row['trace'][0]['after']==row['wrong']
    results['authorization']=dict(v24=auth['base']['totals'],v25=auth['source']['totals'])
    return results


def verify():
    import review25
    assert review25.run()==out('review')
    result=dict(identity=identity(),retained=retained(),planned=planned(),independent=independent(),authority=out('review')['groups'])
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
