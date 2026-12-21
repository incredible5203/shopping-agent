"""Verify the frozen identity, unchanged controls, itemized gains, interference tests and deferrals."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import runpy,sys,json,lzma
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v92-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
doc=lambda k:read(J/(k+'-Codex.json'))
def broad(q):
    old=read(B/'observations-Codex.json')
    summary={}
    for name,value in old.items():
        key=name.replace('terms92','guard93')
        raw=(q/key).read_bytes()
        summary[key]=sha256(raw).hexdigest()
        if summary[key]!=value:
            assert name.split('-')[0]in ('branch','combined')
            data=json.loads(raw)
            restored={k.replace('guard93','terms92',1):v for k,v in data.items()}
            assert len(restored)==len(data)
            assert sha256(json.dumps(restored,sort_keys=True).encode()+b'\n').hexdigest()==value
    assert len(summary)==71
    return summary
def check():
    assert __debug__ and sys.flags.isolated
    freeze='6931c33a0fa42d4b92362675a1d07e50246d9ce9'
    for name in ('agent_v92.py','agent.py','dist/agent.py'):
        p=T['F']/name
        assert check_output(['git','show',freeze+':'+str(p)])==T['base'].encode()
        if '--installed'in sys.argv:assert p.read_bytes()==T['base'].encode()
    assert T['proof']()==doc('sources')
    choice=doc('sources')['programs']['guard93']
    assert choice==doc('checks')['guard93']['program']==doc('coastal')['program']==doc('cross')['source']
    assert choice==doc('mix')['guard93']['program']==doc('next')['programs']['guard93']
    assert doc('sources')['raw']['bytes']==900648 and doc('sources')['programs']['shared']['bytes']==898998
    before=read(B/'observations-Codex.json')
    hashes=doc('observations')
    assert set(hashes)=={f.replace('terms92','guard93')for f in before}
    assert sorted(k.split('-')[0]for k,v in hashes.items()if before[k.replace('guard93','terms92')]!=v)==['branch','combined']
    assert len(list(J.glob('retention-*.json*')))==8
    for f in J.glob('retention-*.json*'):assert f.read_bytes()==(J.parent/'v92-plan'/f.name).read_bytes()
    assert all(not d['changed']for d in doc('cross')['panels'].values())
    assert sum(d['n']for d in doc('cross')['panels'].values())==8056
    sv=doc('survival')['panels']
    assert {k for k,v in sv.items()if v['changed']}=={'cart'}
    assert unpack(J/'survival-Codex.json.xz')['cart']==unpack(J/'matrix-tape-Codex.json.xz')['delta']['guard93']
    assert doc('coastal')['baseline']==read(J.parent/'v92-plan/coastal-Codex.json')['records']
    assert doc('coastal')['groups']['all']['gains']==40
    for arm,lines in doc('shift')['counts'].items():
        assert all(r['matches']==r['correct']==r['n']==32 for r in lines.values())
        assert lines['none']['paid']==32 and all(not lines[k]['paid']for k in ('drop','replace','add'))
    groups=dict(fresh=(608,624,128,48),tape=(520,200,16,80),lamps=(1904,240,64,96),paper=(3936,160,0,0),
         studio=(2168,40,0,0),field=(2832,48,0,0),scope=(644,0,0,0),new=(448,0,0,0),currency=(576,0,0,0),wording=(352,0,0,0))
    for n,(base,edit,price,suffix)in groups.items():
        panel=doc('matrix-'+n)
        stats=panel['groups']
        allrows={k:v['all']for k,v in stats.items()}
        assert allrows['base92']==allrows['shared']and allrows['shared']['correct']==base
        after=allrows['guard93']
        assert after['correct']==base+edit+price and after['gains']==edit+price
        assert all(after[k]==allrows['base92'][k] for k in ('legal','missed'))
        assert stats['guard93']['route/direct']['gains']==stats['guard93']['route/finish']['gains']==(edit+price)//2
        for arm in ('edit','price','guard93'):
            if arm not in allrows:continue
            assert not any(allrows[arm][k]for k in ('lost','new','contacts','sent','extra','calls','adverse'))
        if 'suffix'in stats:
            assert (allrows['edit']['gains'],allrows['price']['gains'],allrows['suffix']['lost'])==(edit,price,suffix)
        else:assert not after['changed']
    tests=doc('next')['panels']
    for n,gain in dict(fresh=64,lamps=64,paper=64,studio=32,tape=0,new=0).items():
        r=tests[n]['stats']['joint']['all']
        assert r['gains']==gain and not any(r[k]for k in ('new','lost','extra','contacts'))
    assert tests['paper']['stats']['always']['all']['lost']==256
    assert tests['lamps']['stats']['mention']['all']['lost']==128
    assert sum(t['paths']for t in doc('paths')['counts'].values())==1466
    clock=runpy.run_path(str(J/'timing-Codex.py'))
    assert clock['summarize'](unpack(J/'repeat-Codex.json.xz'))==doc('repeat')['stats']
    assert read(J.parent/'v92-build/validation-Codex.json')['primary']==read(J.parent/'v87-plan/selected-Codex.json')['panels']['primary']
    for f in J.glob('*-Codex.json.xz'):
        meta=read(f.with_suffix(''))
        assert sha256(f.read_bytes()).hexdigest()==meta.get('archive',meta.get('sha256')),f
    print('Verified the v93 decision on frozen v92 and all retained buyer comparisons.')
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--raw':
        q=Path(sys.argv[2])
        (q/'observations-Codex.json').write_text(json.dumps(broad(q),sort_keys=True,indent=1)+'\n')
    else:check()
