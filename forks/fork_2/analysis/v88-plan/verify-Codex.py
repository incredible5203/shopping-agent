"""Audit decision boundaries from paired rows and independently expand the selected annotations."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).parent
H=J.parent/'v87-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda n:json.loads((J/(n+'-Codex.json')).read_bytes())
rows=lambda n:json.loads(lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes()))
def audit():
    assert __debug__ and sys.flags.isolated
    baseline=(H.parent.parent/'agent_v87.py').read_text()
    assert T['base']==baseline and T['proof'](baseline)==T['proof'](T['original']('terms88'))==dict(annotations=241,bytes_saved=948)
    out=T['build']('terms88')
    assert T['meta'](out)==read('checks')['terms88']['program']
    assert T['share'](T['S']['scoped'](baseline))==T['S']['scoped'](T['share'](baseline))==out
    for arm,m in read('equivalence')['sources'].items():assert m==T['meta'](T['build'](arm))
    e=read('equivalence')['groups']
    assert e['current87']['all']['correct']==2968 and e['current87']['all']['contrast']==752
    assert e['terms88']['all']==dict(total=4576,correct=3720,gain=752,actions=752,charge=432,edits=176,missed=176,
        added=0,contacts=0,contrast=0,extra=0,lost=0,prompts=0)
    assert e['terms88']['original-pay']['correct']==384 and e['terms88']['original']['correct']==1520
    data=rows('equivalence')
    for k,b in data['current87'].items():
        r=data['terms88'][k]
        assert set(r['errors'])<=set(b['errors'])
        assert (r['actions']!=b['actions'])==(bool(b['errors'])and not r['errors'])
        if r['actions']!=b['actions']:
            assert k.endswith('/pay')and ('unauthorized payment'in b['errors']or 'unauthorized edit'in b['errors'])
        if k.endswith('/pay'):assert r['actions']==data['terms88'][k[:-4]]['actions']
        if not k.endswith('/pay'):assert b==r
        if k in data['delivery88']:
            assert r in (data['delivery88'][k],data['edit88'][k])
    protected=rows('protected')
    assert protected['current87']==protected['terms88']==protected['paired88']
    assert read('protected')['groups']['widescope88']['all']==dict(total=400,correct=216,changed=100,gain=28,loss=16,added=24)
    tr=read('transfer')['groups']['terms88']['all']
    assert tr['total']==660 and tr['gain']==96 and tr['actions']==96 and tr['correct']==440
    assert not any(tr[k] for k in ('lost','new','increased','contacts','requests'))
    for k,r in rows('transfer')['terms88'].items():
        if not r['errors']:assert r['actual']['outcome']in ('buy','refuse')
    cost=read('words')['results']
    assert len(cost['expanded']['losses'])==40 and cost['paired88']['total']['higher']==15
    why=read('veto-envelope')['arms']
    assert [why[n]['groups']['all']['changes']['losses']['count']for n in ('bridge','corrected','anchored','isolated')]==[80,64,32,0]
    assert len(read('renewal')['arms']['any-gap']['lost'])==16
    assert len(read('renewal')['arms']['factual']['gained'])==24
    rev=read('revision')['scores']
    assert [rev[k]['groups']['all']['loss']for k in ('scoped','substring','clause','restore')]==[0,56,16,16]
    assert [rev[k]['groups']['all']['correct']for k in ('current','scoped','substring','clause','restore')]==[96,96,64,96,112]
    assert rows('revision')['current']==rows('revision')['scoped']
    earlier=json.loads((J.parent/'v87-plan/selected-Codex.json').read_bytes())
    proof={}
    for path in J.glob('retention-*.json'):proof.update(json.loads(path.read_bytes()))
    assert proof.pop('edits')==dict(earlier['edits']['verified'],bytes=899075,sha256=T['meta'](out)['sha256'])
    assert {k:v['n']for k,v in proof.items()}==dict(dialogue=594,weaving=776,fresh=840,numbers=840,orchard=920,spelling=560,interruptions=60)
    print('Verified the v88 decision against frozen v87.')
if __name__=='__main__':audit()
