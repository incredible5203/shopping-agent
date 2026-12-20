"""Reconcile the published paired record with its immutable controls, without the private replay data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy,json
P=Path(__file__).parent
V=runpy.run_path(str(P/'verify-Codex.py'))
A=P.parent
R=V['read']
def put(q,key,rows):
    (q/(key+'.json')).write_text(json.dumps(rows,sort_keys=True))
def check(q):
    expected=R(P/'audit-Codex.json')
    frozen=V['freeze']
    assert expected['selected']=='answered' and expected['release']is False
    record=P/'outcomes-Codex.json.xz'
    assert V['sha256'](record.read_bytes()).hexdigest()==expected['records']
    assert V['sha256']((A/'v76-plan/outcomes-Codex.json.xz').read_bytes()).hexdigest()==expected['frozen_records']==frozen['reproduced']
    raw=V['unpack'](record)
    (q/'arms').mkdir()
    for arm in expected['sources']:
        (q/'arms'/(arm+'.py')).write_bytes(V['G']['build'](arm).encode())
    put(q,'sources',dict(trials=expected['sources']))
    put(q,'layout',expected['layout'])
    for k,v in V['programs'](q).items():assert expected[k]==v
    for topic,group in raw.items():
        for arm,result in group.items():
            put(q,topic+'-'+arm,group['v76']|result if topic in expected['dispatch']else result)
    observed={}
    assert V['dispatch'](q,observed)==expected['dispatch']
    for k,v in V['interventions'](q,observed).items():assert expected[k]==v
    assert raw==observed
    for name,r in expected['inherited'].items():
        if name not in ('branch','combined'):assert r['digest']==frozen['paired'][name]
    for name,r in expected['retained'].items():
        assert r['source']==expected['sources'][name] and r['current']==49
        for key in ('historical','normalized_results','trace_offsets'):
            assert r[key]==frozen['retained']['directrule'][key]
    print('Archived pairings, adverse controls, fingerprints and retained digests verified.')
if __name__=='__main__':
    assert __debug__
    with TemporaryDirectory()as d:check(Path(d))
