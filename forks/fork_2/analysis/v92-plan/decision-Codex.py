"""Require paired improvement, preserve the counterexamples and verify the source lineage."""
from pathlib import Path
from subprocess import check_output
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda n:json.loads((J/(n+'-Codex.json')).read_bytes())
data=lambda n:json.loads(lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes()))
def verify():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__ and sys.version_info[:3]==(3,12,15)
    pinned='0c452598faf96028ab5086414747cba353e53974'
    for name in ('agent.py','dist/agent.py'):
        assert check_output(['git','show',pinned+':forks/fork_2/'+name])==T['base'].encode()
        if '--installed'in sys.argv:assert (J.parent.parent/name).read_bytes()==T['base'].encode()
    chosen=T['build']('terms92')
    assert chosen==T['nested'](T['unit'](T['slim'](T['base']),'unit'))
    assert chosen==T['slim'](T['unit'](T['nested'](T['base']),'terms92'))
    meta=T['meta'](chosen)
    assert meta==dict(bytes=899911,room=88,sha256='70071c96a756b067338fc9e318a4d62bc0edf5850b05f415f0e3b5b5fd528514')
    assert meta==read('checks')['terms92']['program']==read('cross')['source']==read('coastal')['program']
    assert meta==read('types')['terms92']['final']==read('mix')['terms92']['program']
    assert read('types')['slim']['raw']==T['meta'](T['base'])
    assert read('types')['terms92']['raw']['bytes']==900529
    assert T['meta'](T['build']('slim'))['bytes']==899311
    for name,expected in dict(new=(400,400,448,448),scope=(628,628,644,644),studio=(2040,2104,2104,2168),
            field=(2768,2832,2768,2832),paper=(3680,3680,3936,3936),currency=(224,272,528,576),wording=(224,224,352,352)).items():
        doc=read('dialogue-'+name)
        d=doc['results']
        m={k:v['groups']['all']for k,v in d.items()}
        assert d['slim']['digest']==d['base91']['digest']
        assert tuple(m[k]['correct']for k in ('base91','nested','unit','terms92'))==expected
        effects=data('dialogue-'+name)['delta']
        assert not effects['nested'].keys()&effects['unit'].keys()
        assert effects['terms92']==effects['nested']|effects['unit']
        for arm in ('slim','nested','unit','terms92'):
            assert all(not m[arm][k]for k in ('new','lost','extra','contacts','local','adverse','sent','edits'))
            assert m[arm]['actions']==m[arm]['gains']+(2 if name=='currency'and arm in ('unit','terms92')else 0)
            assert m[arm]['gains']==m['base91']['charges']-m[arm]['charges']
        assert d['terms92']['program']==meta
        paths=read('paths-'+name)
        assert paths['inputs']==doc['inputs']
        a,b=[paths['groups'][k]['all']for k in ('base91','terms92')]
        assert a['correct']==expected[0]and b['correct']==expected[-1]
        assert a['checkout_dispatch']-b['checkout_dispatch']==m['terms92']['gains']
        assert all(a[k]==b[k]for k in ('legal','edits','contacts','forbidden_visits','forbidden_ops'))
        if name in ('paper','studio'):
            assert b['checkout_proposals']-a['checkout_proposals']==(280 if name=='paper'else 140)
    assert read('dialogue-currency')['results']['numeral']['groups']['all']['lost']==16
    wording=read('dialogue-wording')['results']
    assert [wording[k]['groups']['all']['lost']for k in ('literal92','lock','terms92')]==[144,160,0]
    assert read('dialogue-new')['results']['lock']['groups']['all']['lost']==32
    for n,count in [('cross',9),('survival',11)]:
        panels=read(n)['panels']
        assert len(panels)==count and all(not row['changed']for row in panels.values())
    assert not read('coastal')['groups']['all']['changed']
    for p in J.glob('retention-*.json*'):assert p.read_bytes()==(J.parent/'v91-plan'/p.name).read_bytes()
    assert len(list(J.glob('retention-*.json*')))==8
    basket=read('basket')
    assert basket['sources']['joined']['bytes']==900441
    for tag,n in [('tape',200),('studio',40),('paper',160),('field',48)]:
        r=basket['results'][tag]['groups']
        assert r['bound']==r['joined']and r['joined']['all']['gains']==n and not r['joined']['all']['lost']
    assert basket['results']['tape']['groups']['suffix']['all']['lost']==80
    rev=read('revision')['results']
    assert rev['paper']['groups']['both']['all']['lost']==256
    assert rev['paper']['groups']['pause']['revised']['gains']==64
    assert rev['studio']['groups']['mention']['all']['gains']==128
    assert rev['new']['groups']['mention']['all']['lost']==48
    print('Verified the v92 decision against implemented v91 and frozen v90.')
if __name__=='__main__':verify()
