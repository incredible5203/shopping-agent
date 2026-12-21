"""Validate the selected source, its reversible compression and the counterexamples."""
from pathlib import Path
import sys,runpy,json,lzma
from hashlib import sha256
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
load=lambda k:json.loads((J/(k+'-Codex.json')).read_bytes())
def decide():
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__ and sys.version_info[:3]==(3,12,15)
    src,build,narrow,waive,compact=T['base'],T['build'],T['S']['narrow'],T['C']['patch'],T['V']['slim']
    chosen=build('wait90')
    assert chosen==narrow(waive(compact(src)))==waive(narrow(compact(src)))==compact(narrow(waive(src)))
    meta=T['meta'](chosen)
    assert meta==load('checks')['wait90']['program']==load('cross')['source']==load('coastal')['program']==load('other')['program']
    assert [len(t.encode())for t in (src,compact(src),build('scope'),build('waiver'),chosen)]==[899692,899310,899828,899850,899986]
    proof=T['V']['R']['assess']
    data={name:proof(s)for name,s in [('v89',src),('combined',narrow(waive(src)))]}
    assert data['combined']['compacted']==meta['sha256']
    f=J/'annotation-Codex.json'
    if sys.argv[1:]==['--write-proof']:f.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    assert json.loads(f.read_bytes())==json.loads(json.dumps(data))
    field=load('field')['arms']
    assert [field[k]['groups']['all']['correct']for k in ('base89','slim','scope','waiver','wait90')]==[2512,2512,2704,2576,2768]
    g=field['wait90']['groups']['all']
    assert (g['paid'],g['missed'],g['edits'],g['gains'])==(240,64,96,256)
    assert not any(g[k]for k in ('loss','adverse','higher','new'))
    scope=load('scope-check')['results']
    assert [scope[k]['groups']['all']['correct']for k in ('base89','scope','waiver','wait90','repeat90')]==[260,468,292,500,596]
    assert scope['wide']['groups']['all']['loss']==32 and scope['repeat90']['program']['room']==-33
    for name in ('scope','waiver','wait90'):
        assert not any(scope[name]['groups']['all'][k] for k in ('added','adverse','loss','contacts','extra','local','missed'))
    raw=json.loads(lzma.decompress((J/'scope-check-Codex.json.xz').read_bytes()))['delta']
    assert not raw['scope'].keys()&raw['waiver'].keys()and raw['wait90']==raw['scope']|raw['waiver']
    assert load('coastal')['groups']['all']==dict(actions=48,changed=144,charges=40,correct=2024,edits=120,gains=48,missed=0,retry=16,total=2160)
    for k,(n,passed,moved)in dict(closure=(880,592,16),pairs=(4576,3952,368),transfer=(660,440,0),protected=(400,204,0)).items():
        assert load('other')['panels'][k]['totals']==dict(total=n,after=passed,before=passed,changed=moved,gained=0)
    for name in ('fresh','numbers'):
        r=json.loads((J/f'retention-{name}.json').read_bytes())[name]
        archive=(J/f'retention-{name}.json.xz').read_bytes()
        assert sha256(archive).hexdigest()==dict(fresh='4996af184f4b982754fdee3c8310059c1de4f9e2aebd1778a9efce5d039f0bcd',
            numbers='34ec299c4020b52fd08334f50357c49327f4da98bb8641e9b50b3f7e1c2a8ef0')[name]
        d=json.loads(lzma.decompress(archive))
        assert sorted(d)==r['changed']and len(d)==20 and r['n']==840 and r['correct']==544 and not r['gains']
    for name,r in load('cross')['panels'].items():
        g=load('ceiling-'+name)['arms']['patch']['total']
        assert r['n']==g['visits']and r['correct']==g['correct']
        assert not any(g[k]for k in ('new','losses','adverse','increased','contact_change'))
    actor=load('ceiling-speech')['arms']
    assert actor['release']['total']['new']==28 and actor['guarded']['total']['losses']==12
    assert load('caption-stress')['results']['caption']['new']['total']['added']==8
    for n,r in load('change-wait')['panels'].items():
        assert r['changed']==(16 if n=='caption'else 0)
    cart=load('cart-cross')['programs']
    assert cart['wait']['program']==meta and cart['joint']['program']['bytes']==899970
    for k in ('cart','joint'):
        assert cart[k]['groups']['retained']['gains']==240 and cart[k]['groups']['novel']['loss']==80
    for k in ('retained','novel'):assert cart['wait']['groups'][k]['changed']==0
    d=load('denial')['groups']
    assert [d['delta'][k]['totals']['correct']for k in ('original','confirmed-short','restock')]==[48,16,16]
    assert d['target']['restock']['totals']['paid']==0
    print('Selected',meta)
if __name__=='__main__':decide()
