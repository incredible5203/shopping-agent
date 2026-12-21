"""Verify the frozen identity, unchanged controls, itemized gains, interference tests and deferrals."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import runpy,sys,json,lzma
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v93-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
doc=lambda k:read(J/(k+'-Codex.json'))
def broad(q):
    old=read(B/'observations-Codex.json')
    summary={}
    for name,value in old.items():
        key=name.replace('guard93','scope94')
        raw=(q/key).read_bytes()
        summary[key]=sha256(raw).hexdigest()
        if summary[key]!=value:
            assert name.split('-')[0]in ('branch','combined')
            data=json.loads(raw)
            restored={k.replace('scope94','guard93',1):v for k,v in data.items()}
            assert len(restored)==len(data)
            assert sha256(json.dumps(restored,sort_keys=True).encode()+b'\n').hexdigest()==value
    assert len(summary)==71
    return summary
def check():
    assert __debug__ and sys.flags.isolated
    freeze='d7080ee8aa08ed5a34dac91a437e68985a18fc8a'
    for name in ('agent_v93.py','agent.py','dist/agent.py'):
        p=T['F']/name
        assert check_output(['git','show',freeze+':'+str(p)])==T['base'].encode()
        if '--installed'in sys.argv:assert p.read_bytes()==T['base'].encode()
    assert T['proof']()==doc('sources')
    choice=doc('sources')['programs']['scope94']
    assert choice==doc('checks')['scope94']['program']==doc('coastal')['program']==doc('cross')['source']
    assert choice==doc('mix')['scope94']['program']==doc('revision')['programs']['scope94']
    assert doc('sources')['raw']['bytes']==900568 and doc('sources')['programs']['shared']['bytes']==899132
    before=read(B/'observations-Codex.json')
    hashes=doc('observations')
    assert set(hashes)=={f.replace('guard93','scope94')for f in before}
    assert sorted(k.split('-')[0]for k,v in hashes.items()if before[k.replace('scope94','guard93')]!=v)==['branch','combined']
    assert len(list(J.glob('retention-*.json*')))==8
    for f in J.glob('retention-*.json*'):assert f.read_bytes()==(B/f.name).read_bytes()
    cross=doc('cross')['panels']
    assert sum(d['n']for d in cross.values())==8056 and not any(d['changed']for d in cross.values())
    sv=doc('survival')['panels']
    assert {k for k,v in sv.items()if v['changed']}=={'cart'}and sum(p['total']for p in sv.values())==9680
    assert unpack(J/'survival-Codex.json.xz')['cart']==unpack(J/'matrix-tape-Codex.json.xz')['delta']['scope94']
    assert doc('coastal')['baseline']==read(B/'coastal-Codex.json')['records']==doc('coastal')['records']
    assert doc('coastal')['groups']['all']['correct']==2064
    totals=dict(water=(2080,3104),boundary=(976,2112),fresh=(1360,1520),tape=(736,784),lamps=(2208,2208),
        paper=(4096,4096),studio=(2208,2208),field=(2880,2880),scope=(644,644),new=(448,448),currency=(576,576),wording=(352,352))
    assert len(list(J.glob('matrix-*-Codex.json')))==len(totals)
    for n,counts in totals.items():
        d=doc('matrix-'+n)['groups']
        a,b=[d[name]['all']for name in ('base93','scope94')]
        assert (a['correct'],b['correct'])==counts and a['legal']==b['legal']
        assert b['gains']==counts[1]-counts[0] and b['charges']<=a['charges']and b['forbidden']<=a['forbidden']
        assert not any(b[k]for k in 'lost new adverse extra contacts calls sent'.split())
        for route in ('direct','finish'):assert 2*d['scope94']['route/'+route]['gains']==b['gains']
        assert not d['shared']['all']['changed']
        if counts[0]==counts[1]:assert a==b
    for n,values in [('water',[480,256,416,736,896,544,1024]),('boundary',[384,256,464,640,944,656,1136])]:
        d=doc('matrix-'+n)['groups']
        assert [d[k]['all']['gains']for k in ('A','B','C','AB','AC','BC','scope94')]==values
        assert all(not d[k]['all']['lost']for k in ('A','B','C','AB','AC','BC','scope94'))
        assert d['blanket']['all']['lost'] and d['previous']['all']['lost']
    assert d['adjacent']['all']['gains']==976 and not d['exact']['all']['gains']
    h=doc('holdout')['groups']['all']
    assert (h['n'],h['prior'],h['correct'])==(1024,240,816)
    assert not any(h[k]for k in ('new','lost','extra','contacts','adverse'))
    c=doc('continuity')['results']
    assert [c[k]['all']['gains']for k in ('same','wait','together')]==[128,32,160]
    assert not c['together']['all']['lost']and c['sticky']['all']['lost']==272
    r=doc('revision')['panels']['water']['groups']
    assert r['revision']['all']['gains']==64 and r['revision']['message']['lost']==32
    assert r['joint']['all']['lost']==32 and not r['scope94']['all']['lost']
    assert sum(t['paths']for t in doc('paths')['counts'].values())==1704
    assert all(sum(x['counts'])==1601 for x in doc('mix').values())
    assert all(r['correct']==r['matches']==32 for r in doc('shift')['counts']['scope94'].values())
    assert all(t['rows']==978 and t['min_remaining']==0 for t in doc('timing')['stats'].values())
    print('Verified the v94 decision on frozen v93, including paired effects and adverse controls.')
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--raw':
        q=Path(sys.argv[2])
        (q/'observations-Codex.json').write_text(json.dumps(broad(q),sort_keys=True,indent=1)+'\n')
    else:check()
