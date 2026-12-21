"""Verify the frozen identity, unchanged controls, itemized gains, interference tests and deferrals."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import runpy,sys,json,lzma
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v94-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
doc=lambda k:read(J/(k+'-Codex.json'))
def broad(q):
    old=read(B/'observations-Codex.json')
    summary={}
    for name,value in old.items():
        key=name.replace('scope94','linked94')
        raw=(q/key).read_bytes()
        summary[key]=sha256(raw).hexdigest()
        if summary[key]!=value:
            assert name.split('-')[0]in ('branch','combined')
            data=json.loads(raw)
            restored={k.replace('linked94','scope94',1):v for k,v in data.items()}
            assert len(restored)==len(data)
            assert sha256(json.dumps(restored,sort_keys=True).encode()+b'\n').hexdigest()==value
    assert len(summary)==71
    return summary
def check():
    from collections import Counter
    assert __debug__ and sys.flags.isolated and sys.version_info[:2]==(3,12)
    for k in ('agent_v93.py','agent.py','dist/agent.py'):
        p=T['F']/k
        assert check_output(['git','show','d7080ee8a:'+str(p)])==T['base'].encode()
        if '--installed'in sys.argv or k=='agent_v93.py':assert p.read_bytes()==T['base'].encode()
    assert T['proof']()==doc('sources')
    trial=doc('sources')['programs']['linked94']
    assert trial==doc('checks')['linked94']['program']==doc('cross')['source']==doc('coastal')['program']
    assert trial['sha256']==doc('survival')['source']
    for k in ('cross','survival','coastal'):
        assert doc(k)['archive']==read(B/(k+'-Codex.json'))['archive']
    assert len(doc('observations'))==71
    for name,value in read(B/'observations-Codex.json').items():
        if name.split('-')[0]not in ('branch','combined'):
            assert doc('observations')[name.replace('scope94','linked94')]==value
    assert all(v['correct']==v['matches']==32 and (v['paid']==v['tracked']==(32 if k=='none'else 0))
        for k,v in doc('shift')['counts']['linked94'].items())
    assert doc('graph')['source']==doc('sources')['programs']['base93']['sha256']
    assert doc('graph')['loom']==304 and doc('graph')['fields']==600 and not doc('graph')['unresolved']
    assert doc('flow')['counts']['loads']==44699 and doc('flow')['counts']['multiple_origins']==1695
    assert doc('trace')['scenarios']==704 and doc('trace')['coverage']['base93']['observed']==291
    assert doc('trace')['coverage']['linked94']['extra']==['cart_rule']
    assert doc('locals')['base93']['executed']==50 and doc('locals')['linked94']['executed']==62
    assert all(t['rows']==1408 and t['min_remaining']==0 for t in doc('timing')['stats'].values())
    orders=doc('orders')['panels']
    assert len(orders)==13
    safe='lost new contacts local extra harmful sent unconfirmed wrong_before stale ledger'.split()
    out={}
    for arm,correct,charges,forbidden in (('base93',18804,4292,1728),('scope94',21748,1444,464),('linked94',21908,1284,464)):
        total=sum((Counter(p['arms'][arm]['all'])for p in orders.values()),Counter())
        assert (total['n'],total['correct'],total['charges'],total['forbidden'],total['valid'],total['missed'])==(23440,correct,charges,forbidden,6960,144)
        assert not any(total[k]for k in safe)
        out[arm]=total
    assert {k:p['arms']['linked94']['all']['gains']for k,p in orders.items()if p['arms']['linked94']['all']['changed']}=={'boundary':16,'holdout':144}
    log=doc('between')['results']
    for arm,correct in dict(base93=896,scope94=1904,alias=1904,same=2352,wait=2016,linked94=2464,sticky=2016).items():
        r=log[arm]['all']
        assert r['n']==2688 and r['steps']==18864 and r['correct']==correct
        if arm!='sticky':
            assert not any(r.get(k,0)for k in safe)and r['valid']==784 and not r['forbidden']
    assert log['sticky']['all']['lost']==448 and log['linked94']['all']['charges']==224
    assert all(log['linked94'][k]['charges']==112 for k in ('condition','late-status'))
    for arm,n in dict(base93=384,scope94=384,linked94=384,receipt=448,ids=448,both=512).items():
        r=doc('read')['results'][arm]['all']
        assert (r['n'],r['correct'],r['unauthorized'])==(512,n,0)
    fee=doc('conditions')['results']
    assert fee['linked94']['condition/0']['correct']==112 and fee['literal']['all']['lost']==112
    assert fee['linked94']['all']['charges']==336 and fee['literal']['all']['charges']==0
    assert len(list(B.glob('retention-*.json*')))==8
    if '--raw'in sys.argv:
        q=Path(sys.argv[sys.argv.index('--raw')+1])
        assert broad(q)==doc('observations')and 'solved 23 of 23 scenarios'in (q/'store.log').read_text()
        for f in B.glob('retention-*.json*'):assert f.read_bytes()==(q/'focus/retention'/f.name).read_bytes()
    print('Dependency review verified',out)
if __name__=='__main__':check()
