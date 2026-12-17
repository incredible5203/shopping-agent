"""Rebuild both content hashes and check arm-level outcomes, vetoes and loss detectors."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c
import anatomy
import economy

FREEZE='2898505a4411b2a5d4724e724bfb8180f65ff2f1'
SOURCE='d631f297d6f2da170629093c4f7f6a396f6250fc'
COMPACT='ddec1999f4526aedb404640170cb3389bb159bc697ea50095d8bae046512002b'
PROPOSED='8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f'

def report(name):
    return c.read(c.HERE/(name+'.json'))

def identity():
    for path in ('agent_v7.py','agent_v7.json','dist/gate-v7.json'):
        assert c.git(FREEZE,path)==(c.FORK/path).read_bytes()
    meta=c.read(c.FORK/'agent_v7.json')
    frozen=c.control().encode()
    assert c.read(c.FORK/'dist/gate-v7.json')['ok'] and meta['gates']['ok']
    assert meta['version']==7 and meta['artifact']==dict(bytes=len(frozen),sha256=c.PIN)
    assert frozen==c.git(FREEZE,'agent_v7.py')
    for path in ('agent.py','dist/agent.py'):
        assert c.git(meta['build_commit'],path)==c.git(FREEZE,path)==frozen
        assert (c.FORK/path).read_bytes()==c.reduced().encode()==c.git(SOURCE,'agent.py')
    sizes=c.check()
    assert sizes==report('capacity') and sizes['saved']==73890
    assert sizes['widths']['4']==dict(c.info(c.control()),changed_lines=0)
    assert c.info(c.reduced())==dict(sha256=COMPACT,bytes=825901,usable=74098)
    assert c.info(anatomy.reconstruct())==report('trial')==dict(sha256=PROPOSED,bytes=828657,usable=71342)
    assert json.loads(json.dumps(anatomy.graph(),default=sorted))==report('dependencies')
    gate=report('out/build')
    assert gate['artifact_sha256']==COMPACT and gate['source_bytes']==gate['artifact_bytes']==825901
    assert gate['compared']==405 and gate['size_ok'] and gate['ok'] and gate['agent_main'] and gate['similarity_ok']
    assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    return gate['compared']

def preservation():
    base=c.read(c.HERE.parent/'v7-build/out/source.json')
    for label,pin,reach in [('source',COMPACT,1353),('distribution',COMPACT,1353),('trial',PROPOSED,1355)]:
        check=report('out/originality-'+label)
        assert check['static_checks_pass'] and check['sha256']==pin
        assert (check['team']['comparisons'],check['team']['distinct_peer_hashes'])==(95,81)
        assert check['delta']['reach']['candidate']==[reach,reach]
        assert not check['team']['unique_unexplained_matches'] and not check['delta']['new_self_method_collisions']
        data=report('out/'+label)
        assert data['label']==label and data['sha256']==pin
        tests=data['checks']
        timing=tests.pop('limits')
        assert timing['sha256']==pin and timing['results']==base['limits']['results']
        assert timing['median_ms']<=20 and not timing['needs_review']
        if label=='source':
            source=tests
        if label=='distribution':
            assert tests==source
        for key in ('groups','totals','digest','remaining_vs_v0','unchanged_suites','unchanged_extra'):
            assert tests['panels'][key]==base['panels'][key]
        assert tests['prefixes']['history']==dict(base['prefixes']['history'],sha256=pin)
        for key in ('digest','builder','search','stock','choice','changed'):
            assert tests['prefixes'][key]==base['prefixes'][key]
        assert all(tests[k]['equal_except_verified_file_identity'] for k in tests if k!='trace')
        assert tests['decisions']['selected']==base['decisions']['selected']
        assert tests['interactions']['variants']==4 and tests['matrix']['variants']==37
        for name in ('matrix','interactions'):
            for k,val in base[name]['selected'].items():
                if k not in ('sha256','bytes','usable'):
                    assert tests[name]['selected'][k]==val
        assert tests['trace']['equivalent'] and tests['trace']['held_requests_saved']==(30 if label=='trial' else 0)
    return source['panels']['totals']

def experiments():
    r=report('retry/comparison')
    assert len(r['arms'])==24
    assert all(r['checks'].values()) and r['arms']['combined']['sha256']==PROPOSED
    assert r['transform_sha256']==c.sha256((c.HERE/'retry/retry.py').read_bytes()).hexdigest()
    rows={k:r['groups'][ref] for k,ref in r['arms']['combined']['summaries'].items()}
    assert sum(x['n'] for x in rows.values())==1385
    assert not any(x[k] for x in rows.values() for k in ('lost_terminals','lost_successes','more_requests'))
    assert [rows[k]['wire_changes'] for k in ('first','fresh','semantic')]==[6,60,102]
    assert rows['first']['gained_terminals']==3 and rows['first']['unsupported_repeat']==0
    d=report('dispatch')
    assert d['trial']['sha256']==PROPOSED and d['base']['sha256']==COMPACT
    assert len(d['trial']['changed'])==8 and d['trial']['episodes']==90
    assert all(d['trial']['calls'].values())
    seq=report('sequence')
    for arm,pin in [('base',COMPACT),('trial',PROPOSED)]:
        assert seq[arm]['sha256']==pin and len(seq[arm]['attempts'])==12
        for key,record in seq[arm]['attempts'].items():
            case,step=key.split('/')
            veto=arm=='trial' and case!='permitted' and step=='3'
            assert record==dict(next_step=int(step)+1,operation='skip_sale' if veto else 'pay_now')
    e=report('economy')
    assert e['issue']['sha256']==c.info(economy.apply(c.reduced(),'issue'))['sha256']
    assert e['combined']['sha256']==PROPOSED and e['combined']['digest']==e['issue']['digest']
    assert e['base']['totals']['after_hold']==e['end']['totals']['after_hold']==80
    assert all(e[k]['episodes']==96 for k in e)
    assert e['combined']['totals']==dict(e['base']['totals'],calls=720,after_hold=0,changed=20,more_requests=0,saved_micros=12000)
    assert e['combined']['totals']['after_hold']==0 and e['blanket']['totals']['missed_end']==36
    assert all(x['pending']==dict(priced_once=True,reserved_after=0) for x in e.values())
    history=report('history')
    assert history['trial']['sha256']==PROPOSED and history['v7']['sha256']==c.PIN
    for key in ('examples','summary','confirmed_before_stop','decisions'):
        assert history['v7'][key]==history['base'][key]==history['trial'][key]
    assert history['trial']['summary']['changed']==0 and history['trial']['summary']['credited_exact']==44
    assert len(history['price']['decisions']['original']['losses'])==6
    assert len(history['evidence']['decisions']['supplement']['losses'])==2
    risk=report('exposure')
    assert risk['observed']['attempts']==history['trial']['confirmed_before_stop']['purchases_sent']==82
    assert risk['observed']['checkout_refusal']==26 and risk['observed']['repeated']==24
    assert risk['blanket_hold']['summary']['changed_credited']==1
    choice=report('choice')
    assert choice['trial']['sha256']==PROPOSED and not choice['trial']['additional']['changed_actions']
    assert choice['joint']['ungraded_orders']==6 and choice['choice']['adverse_changed']==33
    for a,b in (('base','trial'),('choice','joint')):
        for k in ('additional','entries','states','stale','ungraded_orders','adverse_changed'):
            assert choice[a][k]==choice[b][k]
    assert [choice[k]['entries']['passed'] for k in ('base','choice')]==[20,22]
    assert [choice[k]['additional']['requests'] for k in ('base','choice')]==[619,654]

def independent():
    legacy=report('losses/legacy')['arms']
    assert [legacy[k]['correct'] for k in ('v7','M','G','MG','U','I','MGI','named_issue')]==[504,508,505,510,504,505,511,504]
    assert legacy['named_issue']['identical_to_v7'] and not legacy['named_issue']['losses']
    approval=report('losses/approval')['arms']
    assert approval['MGI']['panels']['primary']['newly_prohibited']==28
    assert all(r['identical_to_v7'] for r in approval['named_issue']['panels'].values())
    for name in ('legacy','ordinary','approval','fresh'):
        assert report('losses/'+name)['arms']['named_issue']['sha256']==PROPOSED
    ordinary=report('losses/ordinary')['arms']
    assert [ordinary[k]['total']['prohibited_retries'] for k in ('v7','named_issue')]==[72,24]
    for group in report('losses/exits')['locked'].values():
        record=group['arms']['named_issue']
        assert record['sha256']==PROPOSED and record['matching_action_steps'] and record['matching_model_prefixes']
    a=report('independent/aggregate')['stages']
    assert a['compact']==a['source']==a['distribution']==dict(a['control'],sha256=COMPACT)
    assert a['control']['sha256']==c.PIN and a['named_issue']['sha256']==PROPOSED
    assert a['named']['sha256']==report('retry/comparison')['arms']['retry']['sha256']
    assert a['issue']['sha256']==report('economy')['issue']['sha256']
    groups=[k for k in a['control'] if k!='sha256']
    for k in groups:
        assert a['named_issue'][k]['changed']==a['issue'][k]['changed']+a['named'][k]['changed']
        assert a['named_issue'][k]['changed_wires']==a['named'][k]['changed_wires']
        assert not a['issue'][k]['changed_wires']
        if k=='dispatch':
            assert all('scripted_calls' not in a[arm][k] for arm in ('control','named','issue','named_issue'))
        else:
            assert a['named_issue'][k]['scripted_calls']==a['issue'][k]['scripted_calls']
    def total(arm,key):
        return sum(a[arm][k].get(key,0) for k in groups)
    assert total('control','observations')==total('named_issue','observations')==2240
    for k in ('entry','transfer','dispatch'):
        trial=a['named_issue'][k]
        assert not any(trial[x] for x in ('lost_valid_retries','new_prohibited_repeats','changed_ungraded',
                                          'changed_protected_wire','changed_through_first_payment'))
        assert trial['valid_retries']==a['control'][k]['valid_retries']
    assert all(total('named_issue',key)==0 for key in ('errors','step_overruns','excess_contacts','changed_completion',
                                                        'changed_customer_messages','non_prefix_request_changes'))
    assert [a['control'][k]['prohibited_repeats'] for k in ('entry','dispatch','transfer')]==[162,51,156]
    assert a['control']['entry']['repeated_despite_exit_risk']==a['named_issue']['entry']['repeated_despite_exit_risk']==24
    assert [a['named_issue'][k]['prohibited_repeats'] for k in ('entry','dispatch','transfer')]==[156,51,54]
    assert [total(k,'scripted_calls') for k in ('control','named','issue','named_issue')]==[17034,17034,16790,16790]
    return dict(observations=2240,calls_saved=244,
                prevented={k:a['control'][k]['prohibited_repeats']-a['named_issue'][k]['prohibited_repeats']
                           for k in ('entry','transfer','dispatch')})

def verify():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    peers=identity()
    observations=preservation()
    experiments()
    review=independent()
    return dict(frozen_v7=FREEZE,source=SOURCE,compact=c.info(c.reduced()),saved_bytes=73890,
                build_comparisons=peers,legacy=observations,remaining_vs_v0=7,trial_only=report('trial'),
                independent=review,historical_changed_prefixes=0,live_gain_measured=False,release='hold')

if __name__=='__main__':
    print(json.dumps(verify(),indent=2,sort_keys=True))
