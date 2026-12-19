"""Verify the frozen baseline, rejected variants, selected behavior and regression evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure18 import *
import proof18

FINAL='QPLNESGM'
REPLAY=('QPNESG','QPNESGM',FINAL)
PROBES={
 'inquiry':('v17','B','Q','P','L','PL','N','E','NE','QP','QPNE','QPLNE',*REPLAY),
 'owner':('v17','S','G','SG','GM','T',*REPLAY),
 'external':('v17','P','L','PL','Q','NE','QPLNE',*REPLAY),
 'independent':('P','Q','NE',*REPLAY),
 'proof':('v17',FINAL),
 'blind':('v17',FINAL),
 'more':('S','G','SG','GM','T',*REPLAY),
 **{k:REPLAY for k in (*lab.RETAINED,'compare') if k not in ('proof','more')}}
EXPECTED={a+'-'+name for name,arms in PROBES.items() for a in arms}

def retained(arm):
    after=lambda k:saved(arm+'-'+k)
    for k in ('stress','stores','holdout','edges','fresh'):
        assert lab.saved(k)==after(k),(arm,k)
    old,new=lab.saved('controls'),after('controls')
    for records in (old,new):
        for v in records.values():
            for e in v['events']:e.pop('line',None)
    assert len(new)==27 and old==new
    old,new=lab.saved('paths'),after('paths')
    assert old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}=={'brand'}
    assert new['brand']==after('contexts')['brand']
    history=verify15.earlier(after('history'))
    assert history==read('../v17/behavior.json')['history']
    checks=after('compare')
    assert checks['sha256']==sha(variant(arm).encode()) and checks['control']==pin()
    assert checks['trial']==arm and checks['reachable']==1129 and not checks['new_matches']
    peers=read('../v17/audit.json')
    hashes=sorted({r['sha256'] for r in peers['comparisons']})
    assert checks['peers']==len(hashes)==peers['peers'] and checks['inventory']==sha(encode(hashes).encode())
    assert checks['changed']==sorted(['CartFit.stated_fit','CartFit.states_needs','CartGate.basket_issue',
                                   'CartGate.late_match','Interview.send','Loom.reconsider_edit'])
    return dict(history=history,controls=len(new),stress=2612,checks=checks)

def previous_sellers():
    old=lab.saved('more')
    changes={}
    for arm in PROBES['more']:
        new=saved(arm+'-more')
        assert old['reply']==new['reply']
        changed=sorted(k for k in old['seller'] if old['seller'][k]!=new['seller'][k])
        changes[arm]=changed
        assert changed==(['compound','missing','unrelated','untyped'] if arm=='T' else ['compound','missing','untyped'])
        assert all(old['seller'][k]['outcome']=='pay' and new['seller'][k]['outcome']=='leave' for k in changed)
    return changes

def check_pairs():
    data={}
    for arm in REPLAY:
        result,table=ledger(arm)
        data[arm]={k:v[arm] for k,v in result.items()}
    data['v17']={k:v['v17'] for k,v in result.items()}
    totals={arm:{k:sum(len(v[k]) if isinstance(v[k],list) else v[k] for v in results.values())
                  for k in ('cases','correct','wrong','missed','purchases','necessary','gain','loss',
                            'actions_changed','calls_changed','messages','paid','steps')}
            for arm,results in data.items()}
    assert totals[FINAL]['cases']==935 and totals[FINAL]['correct']==777 and totals['v17']['correct']==647
    assert (totals['v17']['wrong'],totals[FINAL]['wrong'])==(72,1)
    assert all(not v['loss'] and not v['new_wrong'] for v in data[FINAL].values())
    assert data[FINAL]['provenance']['wrong']==['Z/nested']
    assert all(data[a]['extra_stores']['loss']==['Gallery Masters/cancelled','Gallery Masters/unknown'] for a in REPLAY[:-1])
    changes=Counter()
    for group,old,rows in pairs(FINAL):
        for key,before in old.items():
            after=rows[key]
            if not before['correct']:
                label='wrong' if before['actual'] else 'missed'
                to='correct' if after['correct'] else 'wrong' if after['actual'] else 'missed'
                changes[label+'-'+to]+=1
            if before['cart']!=after['cart'] and not after['actual']:changes['different-unpaid-cart']+=1
            if not before['cart'] and after['cart'] and not after['actual']:changes['extra-unpaid-cart']+=1
    assert changes['wrong-correct']==68 and changes['wrong-missed']==3 and changes['missed-correct']==62
    assert changes['extra-unpaid-cart']==13 and changes['different-unpaid-cart']==53
    assert sum(int(r['new_unpaid_cart']) for r in csv.DictReader(io.StringIO(table)))==13
    return dict(results=data,totals=totals,transitions=dict(changes)),table

def summary():
    deps=saved('dependencies')
    assert deps==normalize(inventory()) and deps['control']==pin()
    assert len(deps['functions'])==1128 and len(deps['fields'])==520
    assert [len(deps['functions'][k]['callers']) for k in ('CartGate.basket_issue','Loom.reconsider_edit',
         'Interview.send','CartFit.stated_fit','CartFit.states_needs')]==[4,1,2,8,10]
    files={p.name[:-8] for p in HERE.glob('*.json.xz')}
    assert files==EXPECTED|{'dependencies'},files^EXPECTED^{'dependencies'}
    stages={}
    for arm in sorted(set().union(*PROBES.values())):
        code=variant(arm).encode()
        assert len(code)<900000
        compile(code,'<trial>','exec')
        stages[arm]=dict(bytes=len(code),sha256=sha(code))
    assert stages['v17']['sha256']==SHA and variant('v17').encode()==SOURCE
    assert stages[FINAL]==dict(bytes=894177,sha256='2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc')
    tests={n:{a:inspect(a,n) for a in PROBES[n]} for n in ('inquiry','owner','external','blind')}
    assert not tests['blind'][FINAL]['confirmation']['new_wrong'] and not tests['blind'][FINAL]['confirmation']['loss']
    assert [(r['correct'],len(r['wrong']),r['missed']) for r in
            (tests['blind'][a]['confirmation'] for a in ('v17',FINAL))]==[(6,6,4),(15,0,1)]
    old=lab.saved('independent')['results']['v17']
    tests['independent']={a:stats(old,saved(a+'-independent'),'independent') for a in PROBES['independent']}
    assert len(tests['inquiry']['B']['questions']['loss'])==4
    assert [tests['inquiry'][a]['numbers']['correct'] for a in ('v17','N','E','NE')]==[25,41,43,59]
    assert [len(tests['owner'][a]['direct']['wrong']) for a in ('v17','S','G','SG','GM',FINAL)]==[22,22,2,2,0,0]
    assert len(tests['external']['P']['extra_stores']['new_wrong'])==2
    data,table=check_pairs()
    assert all(saved(a+'-proof')==proof18.execute(a) for a in PROBES['proof'])
    digests={k:sha((HERE/(k+'.json.xz')).read_bytes()) for k in sorted(files)}
    return dict(control=pin(),selected=FINAL,source=stages,tests=tests,paired=data,
                regressions={a:retained(a) for a in REPLAY},seller=previous_sellers(),digests=digests),table

def replay(names):
    for group,arms in PROBES.items():
        for arm in arms:
            key=arm+'-'+group
            if names and key not in names:continue
            data=proof18.execute(arm) if group=='proof' else collect(group,arm)
            assert normalize(data)==saved(key),key
            print('Replayed',key,flush=True)

if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1:2]==['--only']:
        assert sys.argv[2:] and set(sys.argv[2:])<=EXPECTED
        replay(sys.argv[2:])
        raise SystemExit
    assert sys.argv[1:] in ([],['--record'],['--full'])
    if '--full' in sys.argv:replay([])
    data,table=summary()
    if '--record' in sys.argv:
        write('summary.json',data)
        write('effects.csv',table)
    assert read('summary.json')==data and (HERE/'effects.csv').read_text()==table
    print('Verified',len(EXPECTED),'replays,',len(table.splitlines())-1,'paired records,',FINAL,data['source'][FINAL])
