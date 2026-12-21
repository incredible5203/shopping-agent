"""Pin the selected combination, outcomes, known adverse alternatives and reproduction checks."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,lzma
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda n:json.loads((J/n).read_bytes())
data=lambda n:read(n+'-Codex.json')
def main():
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    prior=read('../v88-build/validation-Codex.json')
    assert T['meta'](T['base'])==prior['source']
    s=T['build']('joint89')
    assert s==T['A']['patch'](T['R']['trial'](T['base'],'factual'))==T['R']['trial'](T['A']['patch'](T['base']),'factual')
    p=T['meta'](s)
    assert p==data('checks')['joint89']['program']==data('field')['program']==data('cross')['programs']['joint89']
    assert p==data('pairs')['results']['joint89']['program']==data('overlap')['joint89']['source']
    assert (p['bytes'],p['room'])==(899692,307)
    assert data('checks')['joint89']['cases']==prior['historical']['replay']
    for n,h in [('amount',136),('factual',96),('joint89',232)]:
        result=data('pairs')['results'][n]['totals']
        assert result['loss']==0 and result['gain']==h and result['correct']==3720+h
    assert data('field')['groups']['all']==dict(total=3072,correct=2512,gains=112,changed=128,
        actions=112,charges=496,edits=96,missed=64)
    a=data('closure')['arms']
    assert a['permanent']['groups']['all']['loss']==112
    row=a['joint89']['groups']['all']
    assert (row['correct'],row['gains'],row['calls'],row['missed'])==(592,96,312,80)
    assert not any(row[k]for k in ('loss','added','forbidden','higher','prompt'))
    for panel in ('protected','transfer'):
        assert data('boundaries')[panel]['outcomes']['joint89']['totals']['changed']==0
    edit=read('retention-edits.json')
    assert sum(x['n']for k,x in edit.items()if k!='interruptions')==1410
    assert edit['interruptions']['correct']==48
    for k,v in edit.items():
        if k=='interruptions':continue
        stats=v['stats']
        assert stats['gains']==stats['changed']==(6 if k=='fan'else 0)
        assert not stats['losses']and not stats['new_errors']
    for n,total,correct,gains,diff in [('fresh',840,544,8,8),('numbers',840,544,8,8),('weaving',776,600,0,8),
        ('dialogue',594,594,0,0),('orchard',920,640,0,0),('spelling',560,360,0,0)]:
        mode='shops'if n in ('orchard','spelling')else n
        info=read(f'retention-{mode}.json')[n]
        assert (info['n'],info['correct'],len(info['gains']),len(info['changed']))==(total,correct,gains,diff)
    assert data('overlap')['stops']['source']['bytes']==900496 and data('overlap')['compact']['source']['bytes']==899938
    print('Both construction orders, successful controls and retained failures agree.')
if __name__=='__main__':main()
