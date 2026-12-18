"""Reproduce the v3 planning decision without creating a build."""
from pathlib import Path
import argparse, csv, io, re, subprocess, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe3 as o, limits3 as l, decision3 as d, matrix3 as m
from decision3 import FINAL, HERE, FORK, read, encode, one, revision, pin, sha

def paired():
    study=read('decision.json')
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    fields=['outcome','finish','actions','steps','contacts','requests','paid_micro','uncertain_micro']
    writer.writerow(['set','case','comparison']+[version+'_'+k for version in ('v2','trial') for k in fields])
    for key in ('episodes','fresh','multi'):
        base=one(study[key],'v2')
        trial=one(study[key],FINAL)
        assert base.keys()==trial.keys()
        def unpack(r):
            if key=='multi':
                tools=r['steps']
                return [tools[-1],r['outcome'],' '.join(tools),len(tools),0,r['paid']//1000,r['paid'],0]
            actions=r.get('wire',r.get('actions'))
            return [r['outcome'],r['end'],o.json.dumps(actions,sort_keys=True,separators=(',',':')),r['steps'],
                    len(r['contacts']),r.get('calls',r.get('requests')),r['paid'],r['unknown']]
        for name in sorted(base):
            left=unpack(base[name])
            right=unpack(trial[name])
            change='outcome' if left[0]!=right[0] else 'action' if left[2]!=right[2] else 'resources' if left!=right else 'same'
            writer.writerow([key,name,change]+left+right)
    return out.getvalue()

def audit():
    pin()
    assert o.dependencies()==read('dependencies.json')
    history=read('archive.json')
    assert history['stats']['all']['episodes']==len(history['episodes'])==720
    assert history['stats']['all']['replies']==1839
    assert history['stats']['all']['query_visible']==0
    assert read('shapes.json')[FINAL+'/all']['notice_shape_accepted']==1817
    a,b=read('matrix.json'),read('decision.json')
    assert len(a['sources'])==len(m.NAMES)==33 and len(b['sources'])==len(d.TRY)==21
    hashes=set()
    for part in (a,b):
        for name,v in part['sources'].items():
            code=revision('' if name=='v2' else name).encode()
            assert len(code)==v['bytes']<900000 and sha(code)==v['sha256']
            hashes.add(sha(code))
    assert len(hashes)==40
    old=one(b['episodes'],'v2')
    new=one(b['episodes'],FINAL)
    assert old==one(a['episodes'],'v2')==read('../v2/checks.json')['episodes']['result']
    assert len(old)==len(new)==68 and new==one(a['episodes'],m.PICK)==one(b['episodes'],FINAL+'J')
    assert [k for k in sorted(old) if new[k]!=old[k]]==['ending-missing','roles-duplicate']
    assert new['roles-duplicate']['outcome']=='pay' and new['ending-missing']['outcome']=='leave'
    remain={k for k,r in new.items() if r['outcome']=='open'}
    assert remain=={'pending','conflict','roles-opaque','roles-ambiguous','roles-unverified','roles-unrelated','ending-failed'}
    assert sum(r['calls'] for r in new.values())==358 and sum(r['calls'] for r in old.values())==361
    assert b['old_checks']['v2']==b['old_checks'][FINAL] and len(b['flows'][FINAL])==24
    for paths in b['flows'].values():
        assert len(paths)==24 and all(any(x[0]=='act' for x in r['events']) for r in paths.values())
    f=one(b['fresh'],FINAL)
    before=one(b['fresh'],'v2')
    assert len(f)==len(before)==103 and before==one(a['fresh'],'v2')
    assert f==one(a['fresh'],m.PICK)==one(b['fresh'],FINAL+'J')
    assert sum(r['requests'] for r in f.values())==603 and sum(r['requests'] for r in before.values())==599
    for collection in (old,new,f,before):
        assert all(r['paid']+r['unknown']<=48855 for r in collection.values())
    def check(group,outcome,cases):
        for case in cases.split():
            record=f[group+'/'+case]
            assert record['outcome']==outcome,(case,record)
    check('ask','pay','ordinary combined total-first namespaced nested-good nested-ok normal bare value with-id courtesy is-ok go-ahead shall early-budget')
    check('ask','leave','address save nested-change nested-denial changed list-error mixed hold other-item wishlist wrapped-log metadata hot hot-changed hot-refusal hot-conditional')
    check('end','leave','empty double missing-claim delivered ok-only')
    check('end','open','silent failed-empty rejected reason multi conflict expired one-step change-after wrong-text')
    check('role','pay','explicit duplicate reverse plain-enum reversed-enum duplicate-driver')
    check('role','leave','alias-alternate swapped-roles')
    check('role','open','invalid unrelated opaque-left opaque-right duplicate-bad enum-opposite')
    check('stock','leave','contact-stock sold-on-reply revised-units line-short line-zero')
    assert not f['end/double-negative']['contacts']
    assert f['stock/pending']['terminal']==['pay'] and f['stock/refusal']['terminal']==['pay','pay']
    assert one(a['fresh'],'W')['stock/pending']['terminal']==['pay','pay']
    assert one(a['fresh'],'X')['end/zero']['outcome']=='leave'
    assert one(a['fresh'],'F')['stock/stale-id']['outcome']=='pay'
    assert one(a['fresh'],'FZ')['stock/one-less']['outcome']=='leave'
    assert one(a['fresh'],'T')['role/alias-alternate']['outcome']=='fault'
    assert one(a['fresh'],'R')['end/ok-only']['outcome']=='open'
    assert one(a['fresh'],'I')['ask/shall']['outcome']=='leave'
    assert one(a['fresh'],'G')['role/opaque-empty']['terminal']
    multi=one(b['multi'],FINAL)
    assert len(multi)==40 and all(('pay' in r['steps'])==key.endswith('/valid') for key,r in multi.items())
    assert len([r for r in one(b['multi'],'P').values() if 'pay' in r['steps']])==10
    branch=one(b['branches'],FINAL)
    assert len(branch)==37 and not branch['notice/why']['contacts']
    assert branch['inverted/only-buy']['terminal']=='open' and branch['inverted/only-decline']['terminal']=='leave'
    assert all(r['outcome']=='pay' for k,r in branch.items() if k.startswith('enum/'))
    assert one(b['branches'],'B')['reserve/need']['sent']==[]
    edge=read('limits.json')['trials']
    pair=one(edge,FINAL)
    assert pair['opaque-normal']['problem']==pair['opaque-swapped']['problem']
    assert pair['opaque-normal']['steps']==pair['opaque-swapped']['steps']
    assert pair['opaque-swapped']['outcome']=='pay'
    assert one(edge,FINAL+'AY')['budget-name']['outcome']=='pay' and 'jar' not in one(edge,FINAL+'AY')['budget-name']['contact'][0]
    assert paired()==(HERE/'paired.csv').read_text()
    print('Pinned v2. Verified 40 distinct source hashes, 68 earlier and 103 fresh worlds, 40 multi-item cases and 37 focused checks.')

def verify(full,raw):
    audit()
    if full:
        assert encode(m.matrix())==(HERE/'matrix.json').read_text()
        assert encode(d.compare())==(HERE/'decision.json').read_text()
        assert encode(l.limits())==encode(read('limits.json')['trials'])
    if raw:
        assert encode(o.archive())==(HERE/'archive.json').read_text()
        assert encode(d.public())==(HERE/'shapes.json').read_text()
        assert l.notes()==read('limits.json')['lists']
        subprocess.run([sys.executable,'-IB',str(HERE.parent/'v2/verify.py'),'--raw'],check=True,cwd=o.ROOT)
    for md in [FORK/'README.md',FORK/'update-plan-agent-v3-Codex-2026-12-18.md',HERE/'protocol.md']:
        for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
            if not link.startswith('https://'):
                assert (md.parent/link).is_file(),link
    pin()
    print('Verified documentation, working source, distribution and freeze.')

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',action='store_true')
    parser.add_argument('--full',action='store_true')
    args=parser.parse_args()
    verify(**vars(args))
