# Verify the v90 review and v91 decision

Use Python 3.12 from the private ORO Git root with the v90 working files in place. The command checks the [manifest](out/verified.json), frozen source, archive record, build evidence and [recipe](replay.md). It rebuilds the trial and summary tables in a temporary directory, checks the normalized local renames and verifies the recorded outcomes, call sites and per-visit comparisons. It does not contact a model or merchant. The command as printed never overwrites the evidence. The original manifest was created with `--write` after the replay files were collected.

Development started on the pinned source with the distribution present. After freezing, the archive, graph, terminal paths, peer scan, rereads and integrity cases were checked against the committed control. Earlier exploratory runs corrected the job list, a literal substitution in the generated comparison, compact local references in the payment diagnostic, the product loader and copying of the mutable cart state. A synthetic change of the merchant's step violated the simulator's own request sequence. Old steps are tested on isolated snapshots. The complete integrity run varies the type of the step and the replay flag, without forcing a discontinuous merchant clock. These results do not test arbitrary future timestamps.

Two exploratory launches read unfinished input panels. Recovery requires the handoff data written by the state job. Repeated comparisons require every selected panel, including speakers. Both were run again after those inputs completed. An interrupted group for a discarded design supplied no acceptance evidence. The run for the final hash completed all 72 jobs, including 13 repeated groups. The [first-read](out/reread.json) and [loose recovery](out/integrity.json) failures remain pinned and reproducible. [CPU measurements](out/cost.json) and inventory describe this environment. A new peer inventory or different load needs a separate comparison.

```bash
python3 -IB - <<'VERIFY91'
import sys,json,re,subprocess,csv,hashlib,ast,itertools
from pathlib import Path
from statistics import median
from collections import Counter
import tempfile
assert __debug__
study91=Path('forks/fork_4/analysis/v91-plan')
z=study91/'out'
def h(b):return hashlib.sha256(b).hexdigest()
raw=(study91/'replay.md').read_bytes()
cells91=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
jobs91=re.search(r"^jobs='(.*?)'.split",raw.decode(),re.M)[1].split()
assert len(set(jobs91))==len(jobs91)==72 and set(cells91)==set(jobs91)|{'common'}
for k,s in cells91.items():compile(s,k,'exec')
env={}
exec(cells91['common'].replace('out.mkdir(parents=True,exist_ok=True)',''),env)
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
root=env['root']
source=env['source']
dist,freeze=[re.search("^"+k+"='([0-9a-f]{40})'",cells91['search'],re.M)[1]for k in ('dist','freeze')]
for f,rev in [(root/'agent_v90.json',freeze),(root/'dist/gate-v90.json',freeze),(env['lab']/'out/verified.json',dist)]:
    assert f.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(f)])
proof=env['get'](env['lab']/'out/verified.json')
for k,x in proof['evidence'].items():assert h((env['lab']/'out'/k).read_bytes())==x,k
for k,x in proof['recipes'].items():assert h((env['lab']/k).read_bytes())==x,k
assert proof['identity']==dict(bytes=899997,sha256=h(env['base'])) and proof['source']==source
assert env['get'](root/'dist/gate-v90.json')['ok']
with tempfile.TemporaryDirectory()as scratch:
    tmp=Path(scratch)
    for k in ('search','tables'):
        st={'print':lambda *a,**kw:None}
        exec(cells91['common'].replace("out=work/'out'",'out=Path('+repr(str(tmp))+')'),st)
        if k=='tables':
            st['get']=lambda p:json.loads((z/p.name).read_bytes())
        exec(cells91[k],st)
    for name in ['coverage.csv','strata.csv','visits.csv','search.json']:
        assert (tmp/name).read_bytes()==(z/name).read_bytes(),name
search=get('search')
pin='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff'
candidate=search['arms']['KSP']
assert candidate==dict(size=899998,usable=1,sha=pin)and search['changed']==['CartLines.basket_effect','Runtime.act']
assert len(search['arms'])==12 and search['arms']['SP']['size']>900000 and search['arms']['K']['size']==898996
scan=get('origin-KSP')
assert scan['sha256']==pin and scan['bytes']==candidate['size'] and scan['static_checks_pass']
assert scan['team']['comparisons']>=222 and not scan['team']['unique_unexplained_matches']
for name,n in {'bindings':20704,'bridges':695,'resolved':695,'function-paths':1441,'resolved-grants':27,'coverage':12,'visits':6374,'history':243}.items():
    assert len(rows(name))==n,(name,len(rows(name)))
graph=get('graph')
assert graph['source']==h(env['base']) and graph['counts']==dict(access=5318,bindings=20704,dispatch=5851,fields=695,functions=1441,observed=1869,observed_calls=1323,receivers=6071)
assert graph['cross']==398 and graph['multiple']==299 and graph['fields_with_uses']==568
assert sum(int(r['resolved_writers'])>1 for r in rows('resolved'))==300
assert len(set(r['variable'] for r in rows('critical')))==58
assert len([r for r in rows('critical') if r['receiver']=='steps'])==56
fn={r['function']:r for r in rows('function-paths')}
assert fn['CartGate.grants']['callers']=='CartGate.message_evidence'and fn['CartGate.message_evidence']['callers']=='Runtime.act'
assert {r['variable']for r in rows('bridges')}=={r['variable']for r in rows('resolved')}
totals={r['panel']:{k:int(v)for k,v in r.items()if k not in ('panel','store','mode')}for r in rows('strata') if r['store']=='all'}
assert len(totals)==24
for row in rows('strata'):assert row['loss']==row['new']=='0'
baseline=env['get'](env['prior90']/'out/verified.json')['coverage']
for k,t in baseline.items():
    u=totals[k]
    assert all(t[x]==u[x]for x in ('n','supported','wrong','after','after_calls','closed','contacts')),k
    assert u['before']==u['after']and u['before_calls']==u['after_calls']and not u['gain']
assert not any(int(r['gain']) for r in rows('visits'))
assert get('disputes')['arms']['KSP']['delta']=={}
for k in 'approval activeclock amounts terms subjects reactivation chosen stores payment listing novel active speakers mixed clashes decision notices observers endpoints permutations handoff actors wider reported'.split():
    a=get(k)['arms']['KSP']
    assert not any(a.get(x)for x in ('delta','new','loss','harm','cache_changes')),k
    assert a.get('sha',pin)==pin
for k in 'dialogue reporting handover attribution unseen conflicts pressure ceilings disputes'.split():
    a=get(k)['arms']['KSP']
    assert not any(a.get(x)for x in ('loss','new','harm')),k
limits=get('ceilings')
for k,r in (limits['base']|limits['arms']['KSP']['delta']).items():
    assert r['closed'] and r['calls']<=int(k.split('/')[-1]) and r['contacts']==1
for name,n in [('meter',396),('recovery',144)]:
    result=get(name)
    assert result['total']==n and not result['changed']
assert get('grammar')['arms']['KSP']['right']==2692 and not get('grammar')['arms']['KSP']['history']
assert not get('extended')['arms']['KSP']['delta']
for k in ('flow','state','renewal'):
    assert get(k)['V']==get(k)['KSP']
assert not get('edge')['arms']['KSP']['delta']
a=get('matrix')
assert len(a['frames'])==240 and len(a['summary'])==8
assert all(v['blocked']==72 and not v['added'] and not v['lost'] for v in a['summary'].values())
for name,n in [('settlement',900),('fees',441),('merchant',600),('channels',192),('exits',192)]:
    d=get(name)
    assert len(d['base'])==n and d['arms']['KSP']['sha']==pin and not d['arms']['KSP']['delta'],name
assert get('merchant')['arms']['KSP']['stats']==env['get'](env['lab']/'out/merchant.json')['arms']['source']['stats']
assert get('settlement')['arms']['KSP']['stats']==dict(graded=680,n=900,closed=900,contacts=800,right=560,wrong=80,supported=120,miss=40,calls=7754)
assert get('fees')['arms']['KSP']['contacts']==240 and get('fees')['arms']['KSP']['calls']==4182
b=get('channels')['arms']
assert len(b['KSPG']['loss'])==10 and not b['KSP']['opened']
assert [len(get('picker')['arms'][k]['loss'])for k in ('last','role','meta')]==[63,18,0]
assert [len(get('picker')['arms'][k]['gain'])for k in ('last','role','meta')]==[63,45,63]
assert len(get('voicepath')['arms']['tail']['loss'])==5
assert len(get('chargecost'))==16
for k,t in get('chargecost').items():
    assert len(t['V']['ns'])==len(t['KSP']['ns'])==12
    assert t['delta']==median(t['KSP']['ns'])-median(t['V']['ns'])<20000000
for k,a in get('cost').items():
    assert all(len(s)==12 for s in a['ns'].values())
    assert a['delta']==median(a['ns']['KSP'])-median(a['ns']['V'])<20000000
assert get('ledger')['V']['digest']==get('ledger')['KSP']['digest'] and get('ledger')['KSP']['n']==8448
assert get('subjects')['arms']['KSP']['n']==780
assert get('amounts')['arms']['KSP']['n']==576
p=get('active-payment')['KSP']
assert not p['delta'] and p['sha256']==pin
assert [p['stats'][k] for k in ('n','first_order','second','unsupported','ack','retry','closed')]==[390,375,273,153,90,30,318]
assert get('payment')['arms']['FIR']['stats']['closed']==38 and get('payment')['arms']['FIR']['stats']['unsupported']==8
assert get('payment')['arms']['V']['stats']['closed']==76 and get('payment')['arms']['V']['stats']['unsupported']==40
assert len(get('listing')['arms']['X']['gain'])==60 and not get('listing')['arms']['X']['loss']
for k in ('four','reply-four'):
    r=get(k)
    assert r['V']==r['joint'] and r['NT']==r['jointNT']
    assert sum(x['hold_if_stale']for x in r['NT'].values())==4 and not any(x['hold_if_stale']for x in r['V'].values())
a=get('restoration')['arms']
assert a['V']['wrong']==176 and len(a['V']['unsafe'])==28 and a['NT']['wrong']==36 and not a['NT']['unsafe']
assert a['jointNT']==a['NT']
for name in 'history integrated'.split():
    d=get(name)
    assert d['pin']==pin and all(not r['diff'] and not r['contacts'] and not r['steps']for r in d['stats'].values())
assert [get('integrated')['stats'][k]['miss']for k in ('single','group')]==[115,109]
assert len(get('active-history')['unchanged'])==4 and set(get('carry')['matched'])=={'pay','rank'}
assert len(rows('critical'))==1611 and len(rows('local-sites'))==1366
t=rows('terminal')
p=[r for r in t if r['mode']=='single']
m=[r for r in p if r['verdict']=='false_decline']
f=[r for r in m if r['plan_return']=='11707']
def ct(data,field):return Counter(r[field]for r in data)
assert (len(t),len(p),len(m),len(f))==(697,537,115,66)
assert ct(m,'material')==dict(item_or_quantity=88,correct_order=20,empty=7)
assert ct(m,'defect')==dict(attribute=88,none=27) and ct(m,'full')==dict(approval_missing=34,correct_order=13,empty=7,item_or_quantity=61)
assert ct(m,'plan_return')=={'11642':12,'11657':18,'11663':12,'11702':4,'11707':66,'11719':2,'11734':1}
assert all(r['visible']=='all_visible' and r['cart_change']=='unchanged' for r in m)
assert all(r['proposal']=='correct_order' and r['different']==r['room']==r['undo_room']=='1' and r['stale']==r['options']=='False' for r in f)
assert ct(f,'edited_skus')=={'2':65,'4':1} and ct(f,'approval')=={'1':20,'0':46}
assert [sum(int(r[k])for r in m) for k in ('bad_held','early_conflicts','positive_observed','missing_need','missing_observation')]==[90,86,25,4,65]
assert sum(int(r['bad_adds']) for r in p if r['verdict']=='correct_order')==29
assert all(r['blocked_valid']=='0'for r in p)
d=get('legacy')
assert len(d['base'])==176 and len(d['arms'])==5
assert d['arms']['KSP']['sha']==pin and d['arms']['KSP']['inside']==0
assert all(not a['delta'] and len(a['blocked'])==4 and a['blocked']==d['arms']['V']['blocked']for a in d['arms'].values())
assert all(d['base'][k]['path']=='BQX' for k in d['arms']['V']['blocked'])
assert len(rows('resolved-charges'))==22
assert len(get('locked'))==13
d=get('products')
assert d['base']==env['get'](env['lab']/'out/products.json')['base']
assert len(d['base'])==64 and d['arms']['KSP']['sha']==pin
for tag,x in d['arms'].items():
    assert not x['groups'].get('loss') and x['groups']['closed']==64
    n=8*sum(k in tag for k in ('S','P'))
    assert len(x['delta'])==n and x['groups'].get('wrong',0)==16-n
    assert x['groups']['calls']==448+4*n and x['groups']['contacts']==64-n
    for k,r in x['delta'].items():
        a=d['base'][k]
        assert a['path']=='BQP' and r['path']=='BX' and r['contacts']==0 and r['closed']
        assert a['wire'][0]==r['wire'][0] and a['stream'][:3]==r['stream'][:3]
    if 'K'in tag:assert x['delta']==d['arms'][tag[1:]or'V']['delta']

assert len(get('edit-policy'))==10 and len(rows('edit-sites'))==1105
ed=get('edit-policy')
for mode in ('single','group'):
    assert ed[mode+'/observed_difference']==ed[mode+'/recorded_alternative']
for k,terms in [('all_unverified',(94,19,9,9)),('different',(87,13,9,0)),('inspect',(60,10,7,0)),('observed_difference',(28,3,2,0))]:
    a=ed['single/'+k]['counts']
    assert tuple(a.get(j,0)for j in ('false_decline','correct_order','correct_decline','eligible'))==terms
assert len([r for r in f if r['key'] in ed['single/observed_difference']['first']])==19
assert len([r for r in f if r['key'] in ed['single/inspect']['first']])==46
assert len([r for r in m if r['full']=='correct_order'and r['approved']=='1'and r['proof']=='0'and r['plan_return']=='11657'])==8
for k,terms in [('V',(8,0,224,32)),('attribute',(8,0,224,32)),('structured',(4,0,240,28)),('both',(0,0,256,24)),('blanket',(0,8,272,16))]:
    a=get('item-options')[k]['summary']
    assert tuple(a.get(j,0)for j in ('wrong','loss','calls','contacts'))==terms and not a.get('open')
assert get('item-options')['both']['bytes']==900004
assert ct([r for r in rows('edit-sites')if r['mode']=='single'and r['held']!=''],'eligible')=={'0':181,'1':574}
with (env['prior90']/'out/terminal.csv').open()as fp:earlier=list(csv.DictReader(fp))
assert len(earlier)==len(t)
for a,b in zip(earlier,t):
    assert all(a[k]==b[k]for k in a if k not in ('checkpoints','plan_return'))
    assert (str(int(a['plan_return'])-1) if a['plan_return'].isdigit() else a['plan_return'])==b['plan_return']
    for u,v in zip(json.loads(a['checkpoints']),json.loads(b['checkpoints']),strict=True):
        assert u[0]==v[0] and u[2:]==v[2:] and v[1]==u[1]-int(u[1]>9885)

assert {k:r['size']for k,r in search['arms'].items()if k in ('initial','loose','S','P','SP','KS','KP')}==dict(initial=899996,loose=899991,S=900694,P=900768,SP=901033,KS=899661,KP=899735)
for tag in ('KSP','KSP_structured'):
    alt=get('item-options')[tag]
    assert alt['sha']==pin and alt['bytes']==899998
    assert tuple(alt['summary'].get(k,0)for k in ('wrong','loss','open','calls','contacts'))==(0,0,0,256,24)
site=rows('locals')
for old,new in (('V','K'),('SP','KSP')):
    a,b=([r for r in site if r['arm']==k]for k in (old,new))
    assert [(r['owner'],r['line'],r['logical'],r['use'])for r in a]==[(r['owner'],r['line'],r['logical'],r['use'])for r in b]
    assert ct([r for r in b if r['owner']=='Runtime.act'],'use')=={'Store':1,'Load':193}
    assert len({r['logical']for r in b if r['owner']=='CartLines.basket_effect'})==29
recheck=get('reread')
for tag,stats in [('V',dict(BQP=72)),('initial',dict(BQP=48,BRQP=18,BRX=6)),('KSP',dict(BQP=48,BRQP=6,BRX=18))]:
    arm=recheck['arms'][tag]
    assert arm['sha']==search['arms'][tag]['sha'] and arm['stats']==stats
    for k,r in arm['delta'].items():
        assert k.split('/')[1]in ('seller','pack')
        assert r['closed'] and r['path']==('BRQP' if k.endswith('/correct') or tag=='initial' and not k.endswith('/partial') else 'BRX')
        assert r['contacts']==int('Q'in r['path']) and r['wire'][0]==recheck['base'][k]['wire'][0]
        assert r['events'][0]['after'] and r['events'][1]['after']==('X'in r['path'])
for k,d in get('refresh')['KSP'].items():
    assert len(d['frames'])==8
    if '/none' in k:
        assert d==get('refresh')['V'][k]
    else:
        for mode,frame in d['frames'].items():
            assert frame['ok']==(mode=='restored') and frame['unclear']==(mode!='restored')
for tag,paths in [('V',dict(BQP=78)),('loose',dict(BRQP=30,BRX=48)),('KSP',dict(BRQP=12,BRX=66))]:
    arm=get('integrity')['arms'][tag]
    assert arm['sha']==search['arms'][tag]['sha'] and arm['stats']==paths
    for k,r in arm['delta'].items():
        mode=k.split('/')[-1]
        valid=mode in ('exact','missing_ok') or tag=='loose' and mode in ('refused','split','error')
        assert r['path']==('BRQP' if valid else 'BRX') and r['closed']
retail=get('retail')
ref=env['get'](env['prior90']/'out/merchant.json')
assert retail['base']==ref['base']|ref['arms']['KAZ']['delta']
assert retail['arms']['V']['stats']==ref['arms']['KAZ']['stats']
a=retail['arms']['KSP']
assert a['sha']==pin and a['stats']==dict(n=492,graded=360,match=284,wrong=76,miss=0,supported=84,closed=476,calls=4090,contacts=432)
assert len(a['delta'])==24 and ct([{'kind':k.split('/')[1]}for k in a['delta']],'kind')=={'seller':12,'pack':12}
assert all(r['supported']==21 and r['wrong']==19 and r['match']==71 for r in a['stores'].values())
for k,r in a['delta'].items():
    old=retail['base'][k]
    assert r['closed'] and r['path']=='BX' and old['path']=='BQP' and old['calls']+4==r['calls'] and not r['contacts']
    assert old['wire'][0]==r['wire'][0] and old['stream'][:3]==r['stream'][:3]
a=get('identity')
assert len(a['base'])==636
assert a['arms']['V']['stats']==dict(n=636,closed=636,calls=4428,contacts=582,graded=324,wrong=120,supported=204,miss=0,right=204)
x=a['arms']['KSP']
assert x['stats']==dict(n=636,closed=624,calls=4908,contacts=462,graded=324,wrong=0,supported=204,miss=0,right=324)
assert x['sha']==pin and set(x['delta'])==set(x['changed']) and x['cost']=={'4':120}
assert all(t==dict(n=212,closed=208,calls=1636,contacts=154,graded=108,wrong=0,supported=68,miss=0,right=108)for t in x['stores'].values())
assert set(x['opened'])=={'/'.join(k) for k in itertools.product('012',('pack','seller'),('no_exit','three'))}
for k,r in x['delta'].items():
    old=a['base'][k]
    assert a['labels'][k.split('/')[1]] is False
    assert old['path']=='BQP' and r['path']==('B' if k in x['opened']else 'BX') and not r['contacts']
    assert old['stream'][:3]==r['stream'][:3] and old['wire'][0]==r['wire'][0] and r['calls']==old['calls']+4
    assert r['events'][0]['after'][2] and r['events'][0]['after'][3:]==old['events'][0]['after'][3:]
assert ct(site,'arm')==dict(V=351,K=351,SP=362,KSP=362)
for name in ('reread','integrity'):
    sample=get(name)
    for k,r in sample['arms']['KSP']['delta'].items():
        assert r['wire'][0]==sample['base'][k]['wire'][0] and r['wire'][1]['code']=='R'
        assert (r['contacts'],r['calls'])==((1,7)if r['path']=='BRQP'else(0,12))

assert len(rows('edit-callers'))==8 and sum(int(r['edits'])for r in rows('edit-callers'))==1105
edits=rows('edit-sites')
for mode,n,positive,absent,eligible,higher in [('single',760,58,139,126,77),('group',345,49,104,97,60)]:
    zed=[r for r in edits if r['mode']==mode]
    assert len(zed)==n and sum('rescue_checkout' in r['callers'] for r in zed)==82
    assert all(r['eligible']=='1' for r in zed if 'rescue_checkout' in r['callers'])
    assert len([r for r in zed if r['positive']=='1'])==positive
    assert len([r for r in zed if r['missing']=='1'])==absent
    assert len([r for r in zed if r['missing']=='1'and r['eligible']=='0'])==eligible
    for name in ('observed_difference','inspect'):
        first=ed[mode+'/'+name]['first']
        sample=[r for r in zed if first.get(r['key'])==int(r['step'])]
        assert len(sample)==len(first)
        assert all(r['callers']=='act@2028>act@12990>act@12896' and r['guard']==r['active']==r['fresh']=='0'for r in sample)
        assert all(r['eligible']=='0' and r['has_detail']==r['price_known']=='1' for r in sample)
        costlier=sum(int(r['alternate_priced'])==int(r['alternate_higher'])>0 for r in sample)
        assert costlier==(len(first) if name=='observed_difference'else higher)
        if name=='observed_difference':assert all(int(r['alternate_outside'])>0 and r['line_present']=='0' for r in sample)
assert len(rows('affected'))==108 and len(rows('item-sites'))==153 and graph['item_functions']==74
fields={r['variable']:r for r in rows('resolved')}
for name,writes,reads in [('cart_at',2,0),('cart_lines',2,61),('unclear',4,12),('checked_at',5,1),('consent',5,10),('cart_view',5,7),('cart_seen_at',5,8)]:
    r=fields['Heron.'+name]
    assert int(r['resolved_writers'])==writes
    if reads:assert len(r['readers'].split('|'))==reads
assert get('listing')['arms']['KSPX']['size']==900110
charges=get('settlement')
assert Counter(k.split('/')[1]for k,r in charges['base'].items()if charges['labels'][k.split('/')[1]] is (not ('P'in r['path'])))==dict(agreed=20,display_other=20,more=20,replayed=20,terms_other=20,unpriced=20)

for name,records in get('locked').items():
    assert records
    for k,x in records.items():assert h((z/(k+'.json')).read_bytes())==x,(name,k)
evidence={p.name:h(p.read_bytes())for p in sorted(z.iterdir())if p.name!='verified.json'}
assert len(evidence)==94,len(evidence)
assert scan['team']['comparisons']>=224 and scan['team']['distinct_peer_hashes']>=209
assert len(get('channels')['base'])==192 and all(k.endswith('/explicit')for k in get('channels')['arms']['KSPG']['loss'])
assert {k:len(get('disputes')['arms'][k]['loss'])for k in ('C','D')}==dict(C=32,D=16)
assert ct(m,'lines')=={'1':60,'2':43,'3':12}and len(ct(m,'world'))==18
assert sum(r['optimal_with_facts']==r['lines'] for r in m if r['material']=='item_or_quantity')==84
assert sum(int(r['bad_adds'])>0 for r in p if r['verdict']=='correct_order')==13
a=get('products')['base']
for j,field in itertools.product(range(4),('seller','pack_size')):
    x,y=[a[f'{j}/{field}/True/{value}/True']['events'] for value in (False,True)]
    assert (x[1]['order']==y[1]['order'])==(field=='seller') and y[1]['have_authority']
    assert y[0]['listing']==['East',3] and y[1]['listing']==(['West',3] if field=='seller' else ['East',2])
result=dict(freezerev=freeze,source=source,dist=dist,control=proof['identity'],build=h((env['lab']/'out/verified.json').read_bytes()),trial='KSP',candidate=candidate,recipe=h(raw),jobs=jobs91,coverage=totals,paid=False,submitted=False,release='hold',evidence=evidence)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(jobs91),len(evidence),result['trial'],candidate)
VERIFY91
```
