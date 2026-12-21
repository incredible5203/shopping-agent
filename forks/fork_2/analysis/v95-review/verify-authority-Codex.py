"""Verify the frozen baseline, every disposable source and all changed primary records."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import json,lzma,sys,runpy
A=Path(__file__).resolve().parent
S=runpy.run_path(str(A/'screen-Codex.py'))
H,X,D,sha,pack,read,ref=[S[k]for k in ('H','X','D','sha','pack','read','ref')]
def doc(name):return read(A/(name+'-Codex.json'))
def archive(name):
    raw=(A/(name+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(name)['archive']
    return json.loads(lzma.decompress(raw))
def check(n):
    m,cs,b=X['control'](n)
    assert sha(pack(cs))==ref['results'][n]['inputs']
    assert sha(pack(b))==ref['results'][n]['baseline']
    for name in screens:
        r=reports[name]['panels'][n]
        delta=changes[name].get(n,{})
        assert delta.keys()<=b.keys() and r['observed']==sha(pack(b|delta))
        summary=Counter()
        groups={}
        for k,c in cs.items():
            t=delta.get(k,b[k])
            flags=H['counts'](c,b[k],t)
            summary.update(flags)
            if k in delta:groups.setdefault(c['script'],Counter()).update(flags)
            if flags['gains']:assert H['overlap'][n]['cases'][k]['group'] in ('edit_payment','edit_only')
        assert r['changed']==groups and r['stats']==summary
    return n
def protection(stats):
    assert not any(stats[x] for x in ('lost','new','extra','local','contacts','unfinished'))
if __name__=='__main__':
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for v in (95,96):
        f=A.parent.parent/('agent_v%d.py'%v)
        assert sha(f.read_bytes())==read(f.with_suffix('.json'))['artifact']['sha256']
    screens=('bounded','phrases')
    reports={n:doc('screen-'+n) for n in screens}
    changes={n:archive('screen-'+n) for n in screens}
    affected=set()
    for n,report in reports.items():
        assert report['program']==H['T']['meta'](H['source'](n))
        total=Counter()
        assert set(report['panels'])==set(D['panels'])
        for key,panel in report['panels'].items():
            assert panel['baseline']==ref['results'][key]['baseline'] and panel['stats']['n']==ref['results'][key]['n']
            if key not in changes[n]:assert panel['observed']==panel['baseline'] and not panel['stats']['changed']
            else:affected.add(key)
            total.update(panel['stats'])
        assert total==report['total']
        assert (total['n'],total['gains'],total['valid'],total['charges'],total['correct'],total['edit'])==(34640,464,10528,1268,33188,0)
        protection(total)
    for name in ('authority','protected','adverse','refusal','schedules'):
        r=doc(name)
        for arm,meta in r['programs'].items():
            assert meta==H['T']['meta'](H['source'](arm)) and meta['room']>=0
        if name!='schedules':archive(name)
    assert doc('authority')['results']['all']['activate']['lost']==10
    assert doc('protected')['results']['all']['phrases']['correct']==568
    adverse=doc('adverse')['results']['all']
    assert adverse['bounded']['lost']==96 and adverse['phrases']['gains']==144
    protection(adverse['phrases'])
    refusal=doc('refusal')['results']
    for arm,correct,charges in [('reset',528,336),('approval',720,96),('amount',768,48),('literal',768,48),('both',816,0)]:
        row=refusal['all'][arm]
        assert (row['n'],row['correct'],row['lost'],row['charges'])==(864,correct,charges,charges)
    assert refusal['studio/quote-label']['amount']['charges']==48
    assert refusal['studio/later-fee']['literal']['charges']==48
    assert refusal['studio/denied']['both']['correct']==0
    protection(refusal['all']['both'])
    assert doc('schedules')['replays']==1500
    S['prep']()
    with get_context('fork').Pool(4)as workers:print(sorted(workers.map(check,sorted(affected))))
    print('Checked 22 primary panels and the control, protected, adverse, refusal and schedule records.')
