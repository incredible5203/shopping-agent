"""Verify the frozen baseline, approved bytes and independent physical v24 comparisons."""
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

PLANNED='dfccbff938e7106a387cd4a46ce1a9d3ae2f2e01'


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
    assert __debug__ and plan.ARM=='CFLTG'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v23.py','agent_v23.json','dist/gate-v23.json','agent_v22.py','agent_v22.json','dist/gate-v22.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=read('out/verified',v.HERE)
    assert v.c.git(PLANNED,'analysis/v24-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['files'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v24-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['frozen'],freeze=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['identity'],**builder.APPROVED)
    with builder.implementation():
        g=plan.graph()
    pilot=v.c.git(builder.FIRST,'agent.py')
    assert pilot==builder.initial.encode()
    import ast
    def methods(text):
        return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(text).body if isinstance(c,ast.ClassDef)
                for m in c.body if isinstance(m,ast.FunctionDef)}
    before,after=methods(pilot),methods(builder.FINAL)
    assert before.keys()==after.keys()
    assert [k for k in before if before[k]!=after[k]]==['CartLines.field_halt']
    check(g,unchanged=1220,introduced_state=[],
          changed=approved['frozen']['changed'],added=['CartLines.field_halt'])
    check(g['after'],**builder.INFO)
    gate=out('build')
    check(gate,ok=True,artifact_sha256=builder.PIN,source_bytes=892546,artifact_bytes=892546,limit_bytes=900000,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=read('out/gate-'+plan.ARM,v.HERE)
    assert gate['compared']>=trial['compared']>=427 and gate['similarity']
    static=out('originality-source')
    assert static==out('originality-distribution')
    check(static,sha256=builder.PIN,bytes=892546,static_checks_pass=True)
    check(static['team'],unique_unexplained_matches=0)
    assert static['team']['comparisons']>=117 and static['team']['distinct_peer_hashes']>=102
    check(static['delta'],added_or_changed_without_static_path=[],new_self_method_collisions=[],newly_unreachable=[])
    assert static['delta']['reach']['candidate']==[1378,1378]
    assert v.c.info(FILES['source'].read_text())==builder.INFO
    return dict(distinct_peers=static['team']['distinct_peer_hashes'],**builder.INFO,source_commit=SOURCE,plan_commit=PLANNED,plan_hash=plan.PIN,initial=builder.FIRST,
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
        assert set(table)==set(dict(jobs(''))) and len(table)==67
        for op,record in table.items():
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=builder.PIN,panel=op)
            assert record['lookups']['text' if op=='anatomy24' else 'physical']>0
            if op!='kept-timing':
                if op=='anatomy24':
                    with builder.implementation():
                        ref=json.loads(json.dumps(plan.graph(),default=sorted))
                else:ref=expected(op)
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
    reach=expected('paths24')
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
        panel=expected(name if name in ('buyer','extra-price','extra-shade') else 'selected-'+name)
        assert panel[plan.ARM]['totals']==pair['after'] and panel['base']['totals']==pair['before']
        t=pair['after']
        check(t,added=0,lost=0,new_open=0,ungraded=0,bad_rewrite=0,extra=0)
        assert t['false_message']<=pair['before']['false_message']
        results[name]=t
    assert len(results)==10
    check(expected('overlap24')[plan.ARM]['totals'],allowed=41,lost=0,risks=10)
    return results


def independent():
    import revision24
    cases={'items':(112,112,16,32,20,8,722),'compounds':(42,42,4,24,4,0,292),
           'prices':(288,48,84,36,84,12,2208),'offers':(24,24,7,5,7,3,190),'consent':(28,28,4,0,4,0,270)}
    results={}
    for name,(n,done,v0,w0,v1,w1,calls) in cases.items():
        data=out('new-'+name)
        base,after=data['base'],data['source']
        assert after==data['distribution'] and after['sha256']==builder.PIN and base['sha256']==v.PIN
        check(base['totals'],n=n,done=done,valid=v0,wrong=w0)
        check(after['totals'],n=n,done=done,valid=v1,wrong=w1,calls=calls,extra=0,lost=0,added=0,
              new_open=0,ungraded=0,bad_rewrite=0)
        first,last=base['rows'],after['rows']
        assert first.keys()==last.keys() and len(last)==n
        for k,r in last.items():
            prev=first[k]
            assert not (prev['valid'] and not r['valid'] or not prev['wrong'] and r['wrong'])
            assert r['done']==prev['done'] and r['calls']<=prev['calls']
            if 'usd' in r:assert r['usd']<=prev['usd']
            if r.get('false_message'):assert prev['false_message']
            if not r.get('graded',True) or r.get('grade')=='preserve':assert prev['wire']==r['wire']
            if name in ('items','compounds'):
                assert len(r['answers'])<=1 and len(r['wire'])<=int(k.split('/')[-1])
                assert round(r['usd']*1e6)==r['calls']*150
                if r['wrong']:assert k.split('/')[0] in ('other','empty','yes','replace') and k.endswith(('/10','/15'))
            if name=='prices':
                if r['grade']=='retry':assert r['valid']
                if r['wrong']:assert k.startswith('gone/') and k.endswith(('/same','/twice'))
        stages=out('stages-'+name)
        assert set(stages)=={'base','C','CFLG','pilot',plan.ARM}|({'loose'} if name=='compounds' else set())
        for code,record in stages.items():
            special=code in ('pilot','loose')
            text=revision24.revised(code) if special else revision24.revised(arm=code)
            check(record,**v.c.info(text))
            if special and name in ('items','compounds'):
                match=first|record['changes']
                if code=='pilot':
                    assert record['totals']['lost']==(2 if name=='items' else 4)
                    lost={k for k,r in first.items() if r['valid'] and not match[k]['valid']}
                    assert lost==({'hyphen/10','hyphen/15'} if name=='items' else
                                  {f'{tag}/{limit}' for tag in ('matching','second') for limit in (11,14)})
                    assert all(last[k]['valid'] and not match[k]['edit'] for k in lost)
                else:
                    assert {k for k,r in match.items() if r['wrong']}=={
                        f'{tag}/{limit}' for tag in ('different','other') for limit in (11,14)}
            else:
                included=(code=='pilot' or 'T' in code or 'C' in code and name=='prices' or
                          'G' in code and name in ('items','compounds'))
                match=last if included else first
            assert record['digest']==sha256(json.dumps(match,sort_keys=True).encode()).hexdigest(),(code,name)
        assert stages[plan.ARM]['totals']==after['totals']
        results[name]=dict(v23=base['totals'],initial=stages['pilot']['totals'],v24=after['totals'])
    extra=out('additional')
    base,trial=extra['base'],extra['source']
    assert trial==extra['distribution'] and trial['sha256']==builder.PIN and base['sha256']==v.PIN
    check(base['totals'],valid=6,wrong=18,n=36,done=36,calls=250)
    check(trial['totals'],valid=7,wrong=0,n=36,done=36,calls=249,extra=0,added=0,lost=0)
    assert base['rows'].keys()==trial['rows'].keys() and len(base['rows'])==36
    for key,r in trial['rows'].items():
        old=base['rows'][key]
        assert r['done'] and not r['wrong'] and (not old['valid'] or r['valid'])
        assert r['calls']<=old['calls'] and len(r['answers'])<=1 and r['usd']<=old['usd']
    results['additional']=dict(v23=base['totals'],v24=trial['totals'])
    return results


def verify():
    result=dict(identity=identity(),retained=retained(),planned=planned(),independent=independent())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
