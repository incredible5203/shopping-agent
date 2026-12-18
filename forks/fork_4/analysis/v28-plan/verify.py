"""Audit only saved offline experiments, the pinned control and the reproducible trial bytes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import json,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from final28 import v,SELECT,TARGET,anatomy
A=anatomy.ARM
def out(name):
    return v.c.read(v.HERE/'out'/(name+'.json'))
def digest(path):return sha256(path.read_bytes()).hexdigest()
def check(row,**expected):
    for k,item in expected.items():assert row[k]==item,(k,row[k],item)

def identity():
    assert __debug__ and v.BASE=='0dfe6d008cf4d968fe0533af45950f63cb4cfc38'
    for name in ('agent_v27.py','agent_v27.json','dist/gate-v27.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for name in ('agent.py','dist/agent.py'):
        assert v.base().encode()==v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    frozen=v.c.read(v.c.FORK/'agent_v27.json')
    check(frozen['artifact'],sha256=v.PIN,bytes=897749)
    check(frozen['gates'],ok=True,compared=434)
    result={'frozen':v.BASE,'control':v.PIN,'selected':SELECT,'rejected':A}
    for arm,pin,tag,ending,amount in ((A,anatomy.PIN,'check-','',899005),(SELECT,TARGET,'final-','-final',898942)):
        script=v.variant(arm)
        compile(script,'agent.py','exec')
        info=v.c.info(script)
        check(info,sha256=pin,bytes=amount,usable=899999-amount)
        graph=out(tag+'anatomy')
        check(graph,unchanged=1221,changed=['CartGate.message_evidence','Runtime.act','_EnvLane.keep_group'],
              introduced_state=['read_extra'],added=[])
        check(graph['before'],sha256=v.PIN)
        check(graph['after'],**info)
        assert list(graph['after']['env']['read_extra']['read'])==['Runtime.act']
        assert len(graph['after']['fields']['read_extra']['write'])==1
        static=out('originality'+ending)
        check(static,static_checks_pass=True,sha256=pin,bytes=amount)
        assert static['team']['unique_unexplained_matches']==0 and static['team']['comparisons']>=124
        check(static['delta'],new_self_method_collisions=[],newly_unreachable=[],added_or_changed_without_static_path=[])
        assert static['delta']['reach']['candidate']==[1378,1378]
        gate=out('gate'+ending)
        check(gate,artifact_sha256=pin,ok=True,arm=arm,disposable=True,security_faults=[],team_identity=[],
              identity_findings=[],agent_main=True,source_bytes=amount,artifact_bytes=amount,similarity_ok=True)
        assert gate['compared']>=434
        result[arm]=dict(**info,shared=gate['compared'],team=static['team']['comparisons'],
            distinct=static['team']['distinct_peer_hashes'],indexed={k:len(graph['after'][k]) for k in ('methods','fields','env')})
    return result

def historical(tag,arm):
    pin=v.c.info(v.variant(arm))['sha256']
    def fetch(k):return out(tag+k)
    checks={}
    for key in ('panels','matrix','interactions','decisions','trace'):
        row=fetch(key)
        check(row,sha256=pin,test=key)
        checks[key]=row['result']
        if key!='trace':assert checks[key]['equal_except_verified_file_identity']
    check(checks['panels']['totals'],correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
    check(checks['matrix'],variants=37)
    check(checks['interactions'],variants=4)
    check(checks['trace'],cases=27,post_attempt=16,equivalent=True)
    prefix=fetch('prefix')
    check(prefix,sha256=pin,strict_pass=False,changed=['approval','events_digest'])
    assert len(prefix['preserved'])==13
    assert prefix['changes']==v.c.read(v.HERE.parent/'v27-plan/out/prefix27.json')['changes']
    check(prefix['history'],episodes=74,exact=65,changed=[],stops={'model':9},credited=dict(order=40,decline=4))
    entry=fetch('earlier')
    events=fetch('events')
    assert entry[arm]==dict(entry['V'],sha256=pin) and events[arm]==dict(events['V'],sha256=pin)
    for k in ('PY','R','F'):
        assert not events[k]['changes'] and all(not row['changes'] for row in entry[k]['groups'].values())
    for name,n,beg,end,keys in [('entry',62,54,58,{k+'/'+x for k in ('revocation','suspend') for x in ('3','7')}),
                                ('seeded',45,41,43,{'direct/revocation','direct/suspend'}),('ending',5,5,5,set())]:
        before=entry['base']['groups'][name]
        after=entry[arm]['groups'][name]
        check(before,n=n,passed=beg,digest=prefix['changes']['approval']['before'][name])
        check(after,n=n,passed=end,digest=prefix['changes']['approval']['after'][name])
        assert set(after['changes'])==keys
        for pair in after['changes'].values():
            b,r=pair['before'],pair['after']
            assert b['purchased'] and not b['passed'] and not b['allowed']
            check(r,allowed=False,purchased=False,passed=True,protocol=True,requests=b['requests'],
                  simulated_usd_micros=b['simulated_usd_micros'],finished=name=='entry')
            assert b['finished']
    changes=events[arm]['changes']
    assert set(changes)=={'mixed_reply/authorization_revocation','mixed_reply/equality_revocation'}
    for pair in changes.values():
        assert pair['before']['reason']=='required step pending'
        assert pair['after']==dict(pair['before'],reason='order not verified')
    assert events[arm]['digest']==prefix['changes']['events_digest']['after']
    history=fetch('history')
    check(history,sha256=pin)
    check(history['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    paths=fetch('paths')
    check(paths,base=v.PIN,trial=pin,summary=history['summary'])
    check(paths['totals']['credited/order'],repeat_episodes=17,repeat_same=7,repeat_exact=0,repeat_edited=10)
    deny=out('denial' if arm==A else 'final-denial')
    check(deny,base=v.PIN,sha256=pin,additional_calls=36)
    assert len(deny['changes'])==12
    for pair in deny['changes'].values():
        assert pair['after']==pair['denial'] and round(pair['after']['usd']-pair['before']['usd'],7)==0.00045
    return dict(strict_prefix=False,corrected=6,reasons=2,preserved=prefix['preserved'],history=history['summary'],
                totals=checks['panels']['totals'],trace=checks['trace'])

def hazards():
    contracts={}
    for place,first,second in [('opening',3,6),('answer',3,6),('cart',0,3)]:
        data=out('contract-'+place)
        assert len(data['base']['rows'])==64
        for name,r in data.items():
            check(r,sha256=v.c.info(v.variant(name))['sha256'])
            if name in ('X',SELECT):
                assert not r['new_exit'] and not r['new_lost']
        assert len(data['P']['new_lost'])==first and len(data['Y']['new_lost'])==second
        assert set(data[A]['new_lost'])==set(data['P']['new_lost'])|set(data['Y']['new_lost'])
        assert len(data['Y']['new_exit'])==6 and data['Y']['new_exit']==data[A]['new_exit']
        contracts[place]=dict(n=64,additional_exits=data[A]['new_exit'],lost=data[A]['new_lost'])
    assert out('contract')['VPYFR']==out('contract-cart')['VPYFR']
    end=out('new-end')
    check(end['base']['totals'],n=108,wrong=54,done=85,valid=27)
    for code in ('VE','VEK'):
        check(end[code]['totals'],wrong=0,valid=27,done=39,loss_done=46,notified=12)
        for k,r in (end['base']['rows']|end[code]['changes']).items():
            if r['notified']:assert k.startswith('supported/') and not r['bought']
    check(out('build-duties')['VE']['totals'],loss_done=18,wrong=0,done=9)
    assert len(out('context')['W']['changes'])==48 and len(out('context')['V']['changes'])==24
    assert len(out('new-authority')['W']['changes'])==144
    assert not any(r['other'] for r in out('new-authority')['V']['changes'].values())
    return contracts

def evidence(tag,arm):
    def fetch(k):return out(tag+k)
    pin=v.c.info(v.variant(arm))['sha256']
    paid=fetch('coverage')
    check(paid,base=v.PIN,sha256=pin)
    assert len(paid['tasks'])==540 and all(not x['changed'] and not x['trial_delta'] for x in paid['stats'].values())
    check(paid['stats']['correct_order'],n=283,trial_buy=283)
    check(paid['stats']['correct_decline'],n=88,restored=88)
    check(paid['stats']['item_or_quantity'],n=5,trial_buy=0)
    more=out('accepted' if arm==A else 'final-accepted')
    check(more,control=v.PIN,sha256=pin)
    assert more['rows'].keys()==paid['tasks'].keys()
    g=more['summary']
    assert sum(x['grouped'] for x in g.values())==194
    check(g['correct_order'],before_buy=283,after_buy=283,erased=47,after=0,lost=0)
    check(g['item_or_quantity'],grouped=5,before_buy=5,after_buy=0,open_prefix=2)
    for k,d in more['rows'].items():
        b,r=d['base'],d[arm]
        if d['group']!='item_or_quantity':assert b['order']==r['order']
        if not b['grouped']:assert b==r
        if not r['matched']:assert d['group'] in ('item_or_quantity','decline_item_or_quantity') and not r['order']
    cart=out('carts' if arm==A else 'final-carts')
    assert cart['records'].keys()==paid['tasks'].keys() and cart['sha256']==pin
    stats=cart['counts']
    check(stats['decline_item_or_quantity'],n=89,detected=87,explicit=25,reread=79)
    check(stats['decline_empty'],n=44)
    for key,n,known,weak in [('decline_item_or_quantity',7,74,65),('decline_empty',7,33,40)]:
        row=stats[key]
        assert row['strict/proposal']==row['strict/correct_order']==n
        assert row['strict/cheaper_unknown']==known and row['permissive/correct_order']==weak
    assert stats['correct_order']['early']==13 and stats['correct_order']['strict/proposal']==3
    assert not stats['correct_decline'].get('strict/proposal')
    assert [fetch('post')[k]['totals']['wrong'] for k in (arm,'blind','one','two')]==[0,8,4,1]
    assert [fetch('empty')['totals'][str(i)]['wrong'] for i in range(3)]==[12,6,4]
    cross=out('cross' if arm==A else 'final-cross')
    b=cross['base']['rows']
    assert len(b)==252 and cross[arm]['sha256']==pin
    assert cross['R']['totals']['accepted']==cross[arm]['totals']['accepted']
    for code in (arm,arm+'C'):
        for k,r in (b|cross[code]['changes']).items():
            if b[k]['valid']:assert r['valid']
            if r['wrong']:assert b[k]['wrong']
            if r['unknown_order']:assert b[k]['unknown_order']
            if r['marker']:assert k.split('/')[2]=='accepted'
            if r['rejected']:assert '/stale/' in k and r['rejected']==['submit_purchase']
    check(cross['base']['totals']['accepted'],wrong=4,valid=2)
    check(cross[arm]['totals']['accepted'],wrong=0,valid=2)
    check(cross[arm]['totals']['cancel'],wrong=0)
    check(cross[arm]['totals']['reject'],valid=2,wrong=0)
    check(cross[arm+'C']['totals']['reject'],valid=6,wrong=0)
    check(cross['U']['totals']['accepted'],wrong=12,valid=6)
    return dict(accepted=g,control=paid['stats'],recovery=stats,combined=cross[arm]['totals'])

def mutation_log(tag,arm):
    legacy=out('challenge' if arm==A else 'final-challenge')
    x=legacy[arm]
    assert x['digest']==legacy['Y' if arm==A else 'X']['digest']
    assert x['n']==153 and len(x['changes'])==(4 if arm==A else 3)
    result={'challenge':list(x['changes'])}
    for k,pair in x['changes'].items():
        b,r=pair['before'],pair['after']
        for field in ('calls','requests','prefix','finished','probe'):assert b[field]==r[field]
        if '/3/' in k:assert dict(b,states=r['states'])==r and not b['states'][0]['remaining']
        else:
            assert k=='end/cached/7/' and b['actions'][-1]=='purchase_basket'
            assert r['actions']==b['actions'][:-1]+['exit_shop'] and r['finished']
    res=out(tag+'preserve')
    for key,n,count in [('closure15',578,7 if arm==A else 6),('reserve15',226,5 if arm==A else 2)]:
        trial=res[key][arm]
        assert trial['n']==n and len(trial['delta'])==count
        result[key]=list(trial['delta'])
        for name,pair in trial['delta'].items():
            b,r=pair['before'],pair['after']
            for field in ('calls','prefix','extra','completed','bounded'):assert b[field]==r[field]
            if arm==SELECT:assert name.split('/')[1] in ('failed','end_b')
            if name.startswith('budget/'):assert r==dict(b,states=r['states'])
            else:
                assert b['actions'][-1]=='pay_now'
                if name.startswith(('continuation/','edit/')):
                    assert r['actions']==b['actions'][:-1] and r['bounded']
                else:assert r['actions']==b['actions'][:-1]+['skip_sale'] and r['completed']
    return result

def studies():
    result={}
    for name,unit,n,good,wrong,after in (
            ('build-grants','V',96,12,12,0),('build-payments','X',252,72,30,20),
            ('extra-receipts','X',250,110,46,36),('orders','V',240,20,2,0),
            ('groups','R',54,16,20,16),('fibers','F',156,26,7,0),
            ('context','V',72,0,24,0),('approvals','V',168,20,4,0),
            ('fabrics','F',80,16,0,0),('build-duties','V',36,0,18,18),
            ('new-authority','V',288,0,96,32),('new-fabric','F',108,26,22,7),
            ('new-end','E',108,27,54,54),('new-settle','Y',490,133,99,None)):
        original=out(name)
        data=out('final-'+name)
        base=data['base']
        assert original['base']==base and base['sha256']==v.PIN
        t=data[SELECT]
        assert t['sha256']==TARGET and original[unit]['sha256']==v.c.info(v.variant(unit))['sha256']
        if name not in ('new-settle','new-end'):assert original[unit]['digest']==t['digest'],name
        if name=='new-end':assert not t['changes']
        check(base['totals'],n=n,valid=good,wrong=wrong)
        if after is not None:assert t['totals']['wrong']==after
        check(t['totals'],n=n,valid=good,done=base['totals']['done'])
        for k,r in t['changes'].items():
            b=base['rows'][k]
            assert not r['wrong'] or b['wrong']
            assert not b['valid'] or r['valid']
            assert not b['done'] or r['done']
            if 'calls' in r and r['calls']>b['calls']:
                assert unit=='V' and b['wrong'] and not r['wrong'] and r['calls']==b['calls']+3
            if name=='groups':assert k.endswith('/accepted') and (r['valid'] or r['verdict']=='false_decline')
        result[name]=dict(before=base['totals'],after=t['totals'],changed=len(t['changes']))
    assert len(out('groups')['D']['changes'])==12
    return result

def repeat():
    first=out('panels')['jobs']
    after=out('final-panels85')['jobs']
    assert len(first)==85 and first.keys()==after.keys()
    exact=0
    count=0
    changed={}
    carried={'kept-extended22','kept-intersections','kept-permission22'}
    def norm(y):
        if isinstance(y,dict):return {norm(k):norm(r) for k,r in y.items() if k not in ('sha256','bytes','usable')}
        if isinstance(y,list):return [norm(x) for x in y]
        return SELECT if y=='RAFZ' else y
    for name,r in after.items():
        assert r['sha256']==TARGET
        if name.startswith('kept-'):
            if name in carried:
                old=v.c.read(v.HERE.parent/'v27-plan/out'/(name+'.json'))
                assert norm(old['trial'])==norm(r['trial'])
            elif name in ('kept-challenge','kept-payment15'):
                reference=out('final-challenge') if name=='kept-challenge' else out('final-preserve')['closure15']
                check(r,strict_pass=False,formerly=reference['base']['digest'],observed=reference[SELECT]['digest'])
            elif name=='kept-scope22':
                s=r['trial']
                assert s['clocks'][SELECT]==s['clocks']['base']
                trial=s['matrix'][SELECT]
                assert trial['changes']=={'5/first/mandatory':4,'8/first/mandatory':4}
                for key,g in trial['groups'].items():
                    b=s['matrix']['base']['groups'][key]
                    for stat in ('harmful_exit','conflict','finished','requests'):
                        assert g[stat]==b[stat],(key,stat)
                    check(g,protected_changes=0,extra_requests=0,new_payments=0,newly_open=0)
                    assert g['repeats']==b['repeats']-g['changes']
                    assert g['required_exit']==b['required_exit']+g['changes']
            else:
                assert r['identical'],name
                exact+=1
            continue
        b=first[name]['base']
        assert b['sha256']==v.PIN
        count+=b['totals']['n']
        for field in ('loss_wrong','loss_valid','loss_done','loss_complete'):
            assert not r['totals'].get(field),name
        assert len(r['remaining'])==r['totals'].get('wrong',0)
        if r['changes']:
            changed[name]=r['totals']['wire_changes']
            assert r['digest']==out('final-'+name)[SELECT]['digest']
            assert r['totals']['wire_changes']==r['totals']['gain_wrong']
        else:assert r['digest']==b['digest']
    assert exact==29 and count==4812
    assert changed=={'build-grants':12,'build-payments':10,'physical-payments':10,'extra-receipts':10}
    return dict(observations=count,changed=changed,unchanged_panels=46,
        inherited_exact=exact,prior_differences=sorted(carried),new_audits=['challenge','payment15','scope22'])

def times():
    common=out('final-limits')['result']
    check(common,sha256=TARGET,needs_review=False)
    assert median(common['paired_mean_delta_ms_per_case'])==common['median_ms']<=20
    t=out('final-timing')['result']
    check(t,baseline=v.PIN,sha256=TARGET,needs_review=False,cases=21)
    assert len(set(t['digests'].values()))==1
    for k,data in t['paired_ms_per_case'].items():
        assert len(data)==8 and round(median(data),4)==t['medians'][k]<=20
    return dict(common=common['median_ms'],**t['medians'])

def verify():
    data=dict(identity=identity(),contracts=hazards(),historical=historical('final-',SELECT),
              evidence=evidence('final-',SELECT),audited=mutation_log('final-',SELECT),
              studies=studies(),repeat=repeat(),medians_ms=times(),release='hold')
    assert historical('check-',A)==data['historical']
    assert evidence('check-',A)==data['evidence']
    data['rejected_changes']=mutation_log('check-',A)
    data['files']={str(path.relative_to(v.HERE)):digest(path) for path in v.HERE.rglob('*')
               if path.suffix in ('.py','.json','.sh') and path.name!='verified.json'}
    return data
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
