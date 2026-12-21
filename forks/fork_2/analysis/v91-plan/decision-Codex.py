"""Reconcile changes against every original contract and reject broader experiments."""
from pathlib import Path
import sys,json,runpy,lzma
from hashlib import sha256
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
load=lambda k:read(J/(k+'-Codex.json'))
def verify():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__ and sys.version_info[:3]==(3,12,15)
    src,build,compact,amount,again,waive,actor=[T[k]for k in ('base','build','compact','amount','repeat','waiver','attribution')]
    tiny=compact(src)
    chosen=build('sender91')
    assert chosen==waive(again(actor(amount(tiny,'bound'))))==compact(actor(amount(waive(again(src)),'bound')))
    meta=T['meta'](chosen)
    assert meta==dict(bytes=899929,room=70,sha256='3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944')
    assert meta==load('checks')['sender91']['program']==load('cross')['source']==load('coastal')['program']
    assert load('types')['sender91']['expanded_proof']['after']==meta['sha256']
    assert load('types')['slim']['one_alias']==T['meta'](src)
    assert load('types')['sender91']['one_alias']['bytes']==900236
    assert T['meta'](tiny)['bytes']==899679
    assert load('mix')['sender91']['program']==meta
    for name,expected in dict(new=(192,304,208,208,224,352,400),scope=(500,516,596,500,516,612,628),
                               studio=(1720,1784,1848,1784,1784,1976,2040),field=(2768,2768,2768,2768,2768,2768,2768)).items():
        d=load('dialogue-'+name)['results']
        m={k:v['groups']['all']for k,v in d.items()}
        assert d['slim']['digest']==d['base90']['digest']
        assert tuple(m[k]['correct']for k in ('base90','bound','again','waiver','nested','joined91','sender91'))==expected
        for arm in ('slim','bound','again','waiver','nested','joined91','sender91'):
            assert all(not m[arm][k]for k in ('new','lost','extra','contacts','local','adverse'))
            assert m[arm]['actions']==m[arm]['gains']==m['base90']['charges']-m[arm]['charges']
        assert d['sender91']['program']==meta
    controls=load('dialogue-new')['results']
    assert controls['unknown91']['groups']['unknown-revised']['lost']==controls['units']['groups']['all']['lost']==16
    assert controls['inclusive']['groups']['exact']['correct']==controls['assume']['groups']['unknown']['correct']==0
    assert controls['sender91']['groups']['nested-after']['gains']==16
    for name,r in load('cross')['panels'].items():
        x=r['scores']['total']
        assert x['gains']==x['changed_calls']==(16 if name=='words'else 0)
        assert not any(x[k]for k in ('new','losses','adverse','increased','contact_change'))
    assert len(load('waiver-state'))==12
    for row in load('waiver-state').values():
        assert row['states'][2]==['',False,None,False,True,3]and row['states'][3]==['',False,None,False,False,4]
        assert row['public']['paid']>0 and not row['errors']
    for n,r in load('survival')['panels'].items():assert r['previous']==r['current']and not r['changed']
    assert len(load('survival')['panels'])==11 and not load('coastal')['groups']['all']['changed']
    for n in ('edits','shops','weaving','dialogue'):
        f='retention-'+n+'.json'
        assert (J/f).read_bytes()==(J.parent/'v89-plan'/f).read_bytes()
    for n in ('numbers','fresh'):
        f='retention-'+n+'.json'
        record=read(J/f)[n]
        assert not json.loads(lzma.decompress((J/(f+'.xz')).read_bytes()))
        assert not record['changed']and record['correct']==544 and record['sha256']==read(J.parent/'v90-plan'/f)[n]['sha256']
    d=load('links')['groups']
    assert [(d[x]['wrong'],d[x]['good'])for x in ('as-is','never','observed')]==[(8,8),(0,0),(0,8)]
    print('Verified the v91 decision against frozen v90.')
if __name__=='__main__':verify()
