"""Verify the frozen controls, paired outcomes, exclusions and reproducibility."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import evidence
from evidence import HERE,FORK
from decision import PICK,BASE
from variants2 import module,source
from episodes import FROZEN
import observations

def get(key):
    return json.loads((HERE/(key+'.json')).read_bytes())

def row(d,table,case,name):
    matches=[r['result'] for r in d[table][case] if name in r['variants']]
    assert len(matches)==1,(table,case,name)
    return matches[0]

def pairs():
    x=get("challenge")
    out=StringIO()
    w=csv.writer(out,lineterminator='\n')
    fields=['outcome','end','actions','steps','contacts','bag','calls','paid_micro','uncertain_micro']
    w.writerow(['group','case','finding']+[v+'_'+k for v in ('v1','trial') for k in fields])
    for case in sorted(x['episodes']):
        before,after=[row(x,'episodes',case,variant) for variant in ('v1',BASE)]
        if case in FROZEN['paired']:
            old=FROZEN['episodes']['cases'][case]
            assert before['calls']==FROZEN['paired'][case]['candidate_calls']
            assert before['paid']==old['paid'] and before['unknown']==old['uncertain']
            assert [a for n,a in before['wire']]==old['sent']
        assert before['bag']==after['bag'],case
        assert after['paid']+after['unknown']<=48855 and after['calls']<=60
        assert len(after['contacts'])<=len(before['contacts'])
        for n,action in after['wire']:
            assert all(other==action for m,other in after['wire'] if m==n)
        if case in ('timeout','lost-pay','lost-decline'):
            assert after['wire'][-1]==after['wire'][-2] and after['end'] and not before['end']
            evidence_type='same-step recovery'
        elif case in ('roles-true','roles-false','roles-swapped','roles-separate','roles-reversed'):
            assert after['outcome']=='pay' and before['outcome']!='pay'
            evidence_type='documented mode recovered'
        elif case in ('ending-missing','ending-failed','roles-unverified'):
            assert before['end'] and not after['end']
            evidence_type='formerly completed without evidence'
        elif case in ('lost-approval','raw-fee'):
            assert before['outcome']=='pay' and after['outcome']=='leave'
            evidence_type='unsupported payment blocked'
        else:
            assert before['outcome']==after['outcome'] and before['end']==after['end'],case
            assert before['wire']==after['wire'],case
            evidence_type='same actions' if after['end'] is not False else 'still open'
        def compact(r):
            sent=' '.join(str(n)+'/'+a['name'] for n,a in r['wire'])
            return [r['outcome'],r['end'] if r['end'] is not None else 'fallback',sent,r['steps'],
                    len(r['contacts']),json.dumps(r['bag'],sort_keys=True),r['calls'],r['paid'],r['unknown']]
        w.writerow(['original' if case in FROZEN['paired'] else 'new',case,evidence_type]+compact(before)+compact(after))
    return out.getvalue()

def verify(raw,full):
    evidence.pin()
    first,second,final=[get(n) for n in ('study','challenge','decision')]
    hashes=set()
    for trial in (first,second,final):
        for name,meta in trial['sources'].items():
            code=source('' if name=='v1' else name).encode()
            assert meta==dict(bytes=len(code),sha256=sha256(code).hexdigest())
            hashes.add(meta['sha256'])
    assert len(hashes)==43 and final['pick']==PICK and final['same_as']==BASE
    assert (HERE/'paired.csv').read_text()==pairs()
    deps=evidence.dependencies()
    assert len(deps)==160 and deps==get('dependencies')
    assert get('released')['counts']['all']['episodes']==720
    assert final['summary']==second['summary'][BASE] and final['summary']['calls']==193
    assert final['fresh']['completed']==25 and len(final['fresh']['open'])==7
    assert final['matched']==dict(episodes=68,challenge=17,paths=71)
    assert set(final['regression']['planned_deltas'])=={'retry/ambiguous','retry/conflict'}
    assert set(final['regression']['additional_deltas'])=={'read-batch'}
    assert set(first['regression']['A']['planned_deltas'])=={'full/yes','renamed/yes'}
    assert not first['regression']['W']['planned_deltas']
    for case in ('repair-exact','repair-many','repair-late'):
        assert row(first,'episodes',case,'K')['outcome']=='leave'
        assert row(second,'episodes',case,BASE)['outcome']=='pay'
    for k in ('search','future'):
        assert row(final,'intent','hot/'+k,BASE+'Z')['outcome']=='pay'
        assert row(final,'intent','hot/'+k,PICK)['outcome']=='leave'
    for k in final['write']:
        assert row(final,'write',k,PICK)['finished']==(k=='same')
    for k in second['paths']:
        r=row(second,'paths',k,BASE)
        if k.startswith('contact/'):
            assert r['finished']==(k.split('/')[1] in 'normal subject confirm combined-units item-approval translated report-ok end-ok end-tool'.split()),k
        if k.startswith('fee/'):
            assert bool(r['sent'])==(k.split('/')[1] in 'plain included zero metadata shipping-note discount per-unit uncapped'.split()),k
    assert row(second,'challenge','loss/unseen-pending','N')['committed']==2
    assert row(second,'challenge','loss/unseen-pending',BASE)['committed']==1
    assert row(second,'challenge','loss/unseen-refusal',BASE)['steps']==[1,1,2]
    assert row(second,'challenge','loss/write-recovery','R')['accepted'] is False
    assert row(second,'challenge','loss/write-recovery',BASE)['accepted']
    for k in second['challenge']:
        r=row(second,'challenge',k,BASE)
        if k.startswith('cart/'):
            assert r['paid']==(k in ('cart/rejected','cart/reapprove'))
        if k.startswith('end/'):
            assert r['finished']==(k in ('end/tool-ok','end/explicit'))
    if raw:
        assert evidence.released()==get('released')
        assert observations.probe(module(PICK))==get('../v1/observations')
    if full:
        subprocess.run([sys.executable,'-IB',str(HERE.parent/'v1/verify.py')]+(['--raw'] if raw else []),check=True)
        for label in ('study','challenge','decision'):
            output=subprocess.check_output([sys.executable,'-IB',str(HERE/(label+'.py'))],cwd=FORK)
            assert output==(HERE/(label+'.json')).read_bytes(),label
            print('Reproduced',label,flush=True)
    for md in [FORK/'README.md',FORK/'update-plan-agent-v2-Codex-2026-12-18.md',HERE/'protocol.md']:
        for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
            if not link.startswith('https://'):
                assert (md.parent/link).is_file(),link
    print('Verified v1 controls, 43 source hashes, paired outcomes, safety exclusions and local links.')

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',action='store_true')
    parser.add_argument('--full',action='store_true')
    args=parser.parse_args()
    verify(args.raw,args.full)
