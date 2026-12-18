"""Verify the frozen baseline, trial identities, row deltas, blockers and regression witnesses."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys,json,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study29 as s
import layout29
from matrix29 import v,ARM,PIN,read

def out(key):
    return v.c.read(v.HERE/'out'/(key+'.json'))

def check(row,**expected):
    for k,item in expected.items():
        assert row[k]==item,(k,row[k],item)

def identity():
    assert __debug__ and v.BASE=='328b968c628b1f4b8fa84424a1e4badc6107b1f5'
    for name in ('agent_v28.py','agent_v28.json','dist/gate-v28.json','agent.py','dist/agent.py'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(v.c.read(v.c.FORK/'agent_v28.json')['artifact'],sha256=v.PIN,bytes=898942)
    assert layout29.run()==out('layout')
    trial=v.variant(ARM)
    compile(trial,'agent.py','exec')
    info=v.c.info(trial)
    check(info,sha256=PIN,bytes=892000,usable=7999)
    graph=out('anatomy')
    check(graph,unchanged=1221,changed=['CartGate.message_evidence','Runtime.act','_EnvLane.keep_group'],
          introduced_state=[],added=[])
    check(graph['before'],sha256=v.PIN)
    check(graph['after'],**info)
    assert list(graph['after']['env']['read_extra']['read'])==['Runtime.act']
    assert list(graph['after']['fields']['read_extra']['write'])==['_EnvLane.keep_group@1725']
    static=out('static')
    check(static,static_checks_pass=True,sha256=PIN,bytes=892000)
    assert static['team']['unique_unexplained_matches']==0 and static['team']['comparisons']>=125
    check(static['delta'],new_self_method_collisions=[],newly_unreachable=[],added_or_changed_without_static_path=[])
    assert static['delta']['reach']['candidate']==[1378,1378]
    gate=out('gate')
    check(gate,artifact_sha256=PIN,ok=True,arm=ARM,disposable=True,security_faults=[],team_identity=[],
          identity_findings=[],agent_main=True,source_bytes=892000,artifact_bytes=892000,similarity_ok=True)
    assert gate['compared']>=435
    return dict(**info,arm=ARM,working=v.PIN,freeze=v.BASE,shared=gate['compared'],
                team=static['team']['comparisons'],distinct=static['team']['distinct_peer_hashes'],
                indexed={k:len(graph['after'][k]) for k in ('methods','fields','env')})

def trials():
    expected={
      'approval':(4,0,4,4),'new-authority':(32,0,0,0),'fresh-statements':(60,12,0,0),
      'fabric':(2,0,26,26),'new-fabric':(7,0,26,26),'fresh-fibers':(22,7,26,26),
      'cross':(16,16,10,18),'joint':(16,12,7,8),'fresh-confirmation':(5,5,1,3)}
    results={}
    for k in ("approval","payment","fabric","joint"):assert not out(k)["K"]["changes"]
    for name in sorted(p.stem[7:] for p in (v.HERE/'out').glob('chosen-*.json')):
        record=out('chosen-'+name)
        control=record['base']
        base=control['rows']
        for dataset in (record,out(name),*([out('q-'+name)] if name in ('joint','cross','fresh-confirmation') else [])):
            assert dataset['base']==control
            for arm,entry in dataset.items():
                check(entry,**v.c.info(v.variant(arm)))
                check(entry,**s.compare(base,base|entry['changes']))
        selected=record[ARM]
        t=selected['totals']
        b=control['totals']
        assert not any(n for k,n in t.items() if k.startswith('loss_'))
        if name in expected:
            assert (b['wrong'],t['wrong'],b['valid'],t['valid'])==expected[name],name
        else:assert not selected['changes'],name
        for key,row in selected['changes'].items():
            old=base[key]
            if row.get('wire')==old.get('wire'):continue
            if name in ('joint','cross','fresh-confirmation'):
                assert not row['wrong'] and not row.get('unknown_order') and not row.get('rejected_order')
                if not row['valid']:
                    assert row['messages']+1==old['messages'] and row['terms'] and row['reason']=='order not verified'
            else:
                assert old['wrong'] and not row['wrong'] and row['done']
                if name in ('approval','new-authority','fresh-statements'):
                    assert row['calls']==old['calls']+3
        assert t.get('ungraded_changes',0)==(4 if name=='joint' else 0)
        results[name]=dict(before=b,after=t)
    assert len(results)==17 and sum(x['after']['n'] for x in results.values())==2803
    d=out('denial')
    check(d,control=v.PIN,sha256=PIN,n=162,extra_calls=144)
    assert len(d['changes'])==48
    for pair in d['changes'].values():
        assert pair['after']==pair['denial'] and round(pair['after']['usd']-pair['before']['usd'],7)==0.00045
    chain=out('chain')
    check(chain[ARM],n=108,invalid_markers=[],wrong=0,sha256=PIN)
    assert chain[ARM]==dict(chain['R'],sha256=PIN)
    combined=chain['base']['rows']|chain[ARM]['changes']
    assert Counter(row['marker'] for k,row in combined.items() if k.split('/')[1]!='clean')=={None:90}
    assert len(chain['RL']['invalid_markers'])==90 and len(chain[ARM]['changed_wire'])==8
    return results

def rejected():
    def stats(key,arm):
        return out(key)[arm]['totals']
    check(stats('new-authority','W'),ungraded_changes=48)
    check(stats('fresh-statements','W'),ungraded_changes=36,wrong=24)
    check(stats('fresh-ending','KHB'),loss_done=12,invalid_notice=12,valid=45)
    check(stats('fresh-ending','H'),loss_done=20)
    check(stats('fresh-ending','E'),loss_done=45)
    check(stats('new-end','E'),wrong=0,done=39)
    check(stats('fresh-settlement','X'),wrong=6,new_exit=24,valid=108)
    check(stats('fresh-settlement','Y'),loss_valid=28,new_exit=32)
    check(stats('fresh-settlement','base'),wrong=24,new_exit=16,valid=108)
    for name in ('contract-cart','contract-answer','contract-opening'):
        z=out(name)
        check(z[ARM],sha256=PIN,n=64,changes={},new_exit=[],new_lost=[])
        assert len(z['Y']['new_exit'])==6 and z['Y']['new_lost']
    for arm in ('A','C'):
        check(stats('fresh-confirmation',arm),loss_wrong=7,loss_unknown_order=2)
        check(stats('q-fresh-confirmation','K'+arm+'Q'),valid=2,wrong=5,unknown_order=4)
    check(stats('fresh-confirmation','KVFXRCA'),loss_wrong=14,loss_unknown_order=4)
    check(stats('fresh-confirmation','U'),loss_wrong=44)
    check(stats('cross','U'),loss_wrong=32,loss_unknown_order=28)
    return dict(unguarded_new_wrong=14,unjustified_exits_added=8,false_notices=12,
                changed_unrelated=48,untrusted_markers=90)

def previous(data):
    """Update only the selected artifact identity in a v28 result."""
    if isinstance(data,list):return [previous(x) for x in data]
    if isinstance(data,dict):
        result={previous(k):previous(x) for k,x in data.items()}
        if data.get('sha256')==v.PIN:
            for k,old,new in [('bytes',898942,892000),('usable',1057,7999)]:
                if k in data:
                    assert data[k]==old
                    result[k]=new
        return result
    return {'VXFR':ARM,v.PIN:PIN}.get(data,data)

def retained():
    matrix=out('matrix85')
    check(matrix,control=v.PIN,sha256=PIN)
    ref=read('final-panels85')['jobs']
    assert ref.keys()==matrix['jobs'].keys() and len(ref)==85
    unmatched={}
    differences=[]
    errors={}
    same=paired=n=0
    for name,row in matrix['jobs'].items():
        old=ref[name]
        check(old,sha256=v.PIN)
        check(row,sha256=PIN)
        if not name.startswith('kept-'):
            check(row,control=v.PIN,changes={},digest=old['digest'],before_digest=old['digest'],before=row['totals'])
            assert len(row['remaining'])==row['totals'].get('wrong',0)
            if row['remaining']:errors[name]=len(row['remaining'])
            n+=row['totals']['n']
            paired+=1
        elif 'strict_pass' in row:
            check(row,strict_pass=False,matched_v28=True,observed=old['observed'],n=old['n'])
            unmatched[name]=row['n']
        else:
            check(row,identical=old['identical'],control=old['control'],panel=old['panel'])
            if row['identical']:same+=1
            else:
                assert row['trial']==previous(old['trial'])
                assert s.digest(row['trial'])==row['result_sha256']
                differences.append(name)
    assert (same,paired,n,len(errors),sum(errors.values()))==(29,50,4812,14,157)
    assert unmatched=={'kept-challenge':153,'kept-payment15':578}
    assert sorted(differences)==['kept-'+s for s in ('extended22','intersections','permission22','scope22')]
    for name in ('prefix','scope','post','empty','events','challenge','earlier','preserve','history'):
        assert out(name)==previous(read('final-'+name)),name
    prefix=out('prefix')
    check(prefix,strict_pass=False,changed=['approval','events_digest'])
    assert len(prefix['preserved'])==13
    check(prefix['history'],episodes=74,exact=65,changed=[],stops={'model':9},credited=dict(order=40,decline=4))
    hist=out('history')['summary']
    check(hist,replayed=74,exact=65,credited_exact=44,changed=0)
    check(out('paths'),base=v.PIN,trial=PIN,summary=hist)
    check(out('paths')['totals']['credited/order'],repeat_episodes=17,repeat_same=7,repeat_exact=0,repeat_edited=10)
    return dict(paired=paired,observations=n,old_exact=same,old_differences=differences,original_failures=unmatched,
                outstanding=errors,prefix_strict=False,prefix_delta=prefix['changed'],history=hist)

def store():
    accept=out('accepted')
    coverage=out('coverage')
    carts=out('carts')
    recovery=out('recovery')
    check(accept,control=v.PIN,sha256=PIN)
    check(coverage,base=v.PIN,sha256=PIN)
    check(carts,base=v.PIN,sha256=PIN,records=read('final-carts')['records'])
    check(recovery,control=v.PIN,trial=PIN)
    assert len(accept['rows'])==540
    assert accept['rows'].keys()==coverage['tasks'].keys()==carts['records'].keys()==recovery['records'].keys()
    assert all(r['base']==r[ARM] for r in accept['rows'].values())
    for r in coverage['stats'].values():check(r,changed=0,lost=0,new=0,trial_delta=0)
    summary=Counter()
    for r in accept['summary'].values():summary.update(r)
    check(summary,n=540,grouped=194,open_prefix=3,changed=0,lost=0,erased=2,after=2)
    review={}
    for group,size,unknown,both,missing,present,initial,final in [
          ('decline_item_or_quantity',89,74,3,303,1,62,68),('decline_empty',44,33,5,130,4,35,40)]:
        row=recovery['totals'][group]
        check(row,n=size,**{'strict/0/cheaper_unknown':unknown,'initial/omitted':unknown-both,'initial/both':both,
                            'lines/field_absent':missing,'lines/field_present':present})
        for i in range(3):
            assert row[f'strict/{i}/proposal']==row[f'strict/{i}/correct_order']==7
            assert row[f'complete_contract/{i}/proposal']==row[f'complete_contract/{i}/correct_order']==(initial if i==0 else final)
        review[group]=dict(n=size,strict=7,cheaper_unresolved=unknown,only_detailed=unknown-both,
                           hypothetical=[initial,final],additional_comparisons=row['comparisons/1'])
    totals=recovery['totals']
    assert not any(k.endswith('/proposal') for k in totals['correct_decline'])
    check(totals['correct_order'],n=283,**{'strict/0/proposal':3,'complete_contract/2/proposal':6})
    assert [out('post')[k]['totals']['wrong'] for k in ('blind','one','two')]==[8,4,1]
    assert [out('empty')['totals'][str(i)]['wrong'] for i in range(3)]==[12,6,4]
    paired=v.HERE.parent/'v26-eval/paired.csv'
    with paired.open() as stream:ledger={r['task']:r for r in csv.DictReader(stream)}
    assert set(ledger)==set(accept['rows'])
    endpoints={}
    for task,pair in accept['rows'].items():
        payment=ledger[task]
        assert payment['v26_state']==pair['group']
        if not pair['group'].startswith('decline_fit'):continue
        row=pair[ARM]
        cart=carts['records'][task]
        assert row['matched'] and not row['flags']
        if pair['group']=='decline_fit_ready':
            bucket='owner' if not row['ok'] else 'approval_due' if row['due'] else 'clear'
            if bucket=='owner':check(cart,column='brand',unowned=2)
        else:
            assert row['ok'] and row['due']
            bucket='missing_with_'+str(row['messages'])+'_messages'
        endpoints.setdefault(bucket,Counter()).update([payment['change']])
    assert endpoints==dict(owner={'missed':2},approval_due={'lost':7,'missed':1},clear={'lost':7,'missed':3},
                          missing_with_2_messages={'lost':1,'missed':3},missing_with_3_messages={'lost':4,'missed':3})
    return dict(accepted=summary,recovery=review,ready_and_missing=endpoints,paid_ledger=sha256(paired.read_bytes()).hexdigest())

def controls():
    dataset={}
    for name in ('panels','matrix','interactions','decisions','trace','limits'):
        r=out(name)
        check(r,sha256=PIN,test=name)
        dataset[name]=r['result']
        if name not in ('limits','trace'):assert r['result']['equal_except_verified_file_identity']
    check(dataset['panels']['totals'],correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
    check(dataset['matrix'],variants=37)
    for k in ('interactions','decisions'):check(dataset[k],variants=4)
    check(dataset['trace'],cases=27,post_attempt=16,equivalent=True)
    check(dataset['limits'],needs_review=False)
    t=out('timing')
    check(t,baseline=v.PIN,sha256=PIN,cases=21,needs_review=False)
    assert len(set(t['digests'].values()))==1
    assert all(len(s)==8 for s in t['paired_ms_per_case'].values())
    return dict(reference=dataset['panels']['totals'],limits_delta_ms=dataset['limits']['median_ms'],
                paired_delta_ms=t['medians'],traces=dataset['trace'])

def run():
    report=dict(identity=identity(),retained=retained(),comparisons=trials(),negative_controls=rejected(),
                histories=store(),regressions=controls(),release='hold',offline=True)
    files=[*v.HERE.glob('*.py'),*v.HERE.glob('*.sh'),*(v.HERE/'out').glob('*.json')]
    report['files']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                     for p in files if p.name!='verified.json'}
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
