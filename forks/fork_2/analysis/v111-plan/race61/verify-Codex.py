"""Reconcile proposed bytes, per-visit observations and archive provenance. Use --capture only in a new study."""
from pathlib import Path
import csv, json, hashlib, lzma, sys, runpy
N=Path(__file__).resolve().parent
D=N.parent
F=N.parents[2]
A=runpy.run_path(str(N/'arms-Codex.py'))
read=lambda p: json.loads(p.read_bytes())
sha=A['sha']
def doc(name):return read(N/(name+'-Codex.json'))
def table(name):
    with open(N/(name+'-Codex.tsv'))as f:return list(csv.DictReader(f,delimiter='\t'))
def capture(q):
    meta=read(q/'meta.json')
    res={}
    for name in ('combined','approval','constraints','screen-joint'):
        a=read(q/(name+'-Codex.json'))
        payload=(q/(name+'-Codex.json.xz')).read_bytes()
        assert sha(payload)==a['archive']
        data=json.loads(lzma.decompress(payload))
        if name=='screen-joint':
            assert not data and a['program']==meta['joint']
            assert a['results']==read(D/'screen-guard-Codex.json')['results']
            res[name]=a
        else:
            assert a['programs']['joint']==meta['joint']
            assert a['stats']['joint']==read(D/(name+'-Codex.json'))['stats']['guard']
            if name=='combined':
                assert data['delta']['joint']==data['delta']['guard']==data['delta']['literal']==data['delta']['bounds']
                assert a['digests']['guard']==a['digests']['joint']
            else:assert data['rows']['joint']==data['rows']['guard']
            res[name]=dict(archive=a['archive'],stats={k:v['all']for k,v in a['stats'].items()},
                           programs=a['programs'],matched_guard=True,orders=a.get('orders'),digests=a.get('digests'))
    res.update(gates=read(q/'gates.json'),builder=read(q/'build.json'),team=(q/'team.txt').read_text().splitlines(),
               candidates={k:meta[k]for k in ('base110','compact','guard','literal','bounds','joint','wide','pilot','pre_joint')})
    (N/'checks-Codex.json').write_text(json.dumps(res,sort_keys=True,indent=1)+'\n')
def verify():
    x=doc('checks')
    control=(F/'agent_v110.py').read_bytes()
    assert sha(control)==A['pins']['base110']
    assert control==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    previous=runpy.run_path(str(D/'trials-Codex.py'))
    guard=next(s for k,s in previous['variants'](control)if k=='guard')
    assert sha(guard.encode())==A['pins']['guard']
    source=A['change'](guard,['literal','bounds']).encode()
    compile(source,'<trial>','exec')
    h=sha(source)
    assert h=='b3c0c91711b62d331cc4fcda164b80002a643b60511efcb70a060b647209fac3'
    meta=x['candidates']['joint']
    assert meta==dict(bytes=len(source),room=899999-len(source),sha256=h)
    b,g,t=x['builder'],x['gates'],x['team']
    assert b['ok'] and b['similarity_ok']and h==b['artifact_sha256']==g['sha256']
    assert b['artifact_bytes']==b['source_bytes']==g['bytes']==899972
    assert b['compared']>=168 and t[0].startswith('artifact '+h)and t[-1]=='worst 0'and len(t)>=188
    assert not g['static_findings'] and g['current_passed']==49 and g['transport_equal'] and g['independent_equal']
    assert g['historical']==read(D/'gates-guard-Codex.json')['gates']['historical']
    assert sum(r['n']for r in x['screen-joint']['results'].values())==39554
    for name in ('combined','approval','constraints'):
        row=x[name]
        assert row['matched_guard'] and row['programs']['joint']==meta
        assert row['stats']['joint']==read(D/(name+'-Codex.json'))['stats']['guard']['all']
    e=doc('entry')
    assert e['programs']['joint']==meta
    for section in ('rows','adverse'):
        base=e[section]['base110']
        for k,r in e[section]['joint'].items():
            assert not base[k]['correct'] or r['correct']
            assert not r['wrong_edit'] or base[k]['wrong_edit']
            assert bool(r['paid'])==bool(r['valid']) if r['correct']else bool(r['paid'])!=bool(r['valid'])
            assert all(c['name']!='message_customer'for c in r['calls'])
        print(section,len(base),sum(r['correct']for r in base.values()),sum(r['correct']for r in e[section]['joint'].values()))
    assert sum(r['correct']for r in e['rows']['joint'].values())==96
    assert sum(r['correct']for r in e['adverse']['joint'].values())==20
    assert sum(r['correct']and not e['adverse']['wide'][k]['correct'] for k,r in e['adverse']['base110'].items())==4
    assert len(table('questions'))==344 and len(table('targets'))==180
    assert len(table('contacts'))==1440 and len(table('ranking'))==300
    assert len(table('requests'))==144 and all(r['joint']=='refuted/confirmed'for r in table('requests'))
    assert len(table('limits'))==760 and all(r['joint']==r['expected']for r in table('limits'))
    assert doc('measure')['stress']['joint']==['bare','options','range']
    assert doc('adapt')['summary']['single/all']['lost']==24
    for f,digest in doc('field')['sources'].items():
        assert sha((N.parents[4]/'winners/research/race61-2026-12-22'/f).read_bytes())==digest
    print('Verified',meta,b['compared'],len(t)-2)
if __name__=='__main__':
    if len(sys.argv)>1:
        assert sys.argv[1]=='--capture'
        capture(Path(sys.argv[2]))
    verify()
    files={p.name:sha(p.read_bytes())for p in sorted(N.iterdir())if p.is_file()and p.suffix in ('.py','.tsv','.json')and p.name!='manifest-Codex.json'}
    if len(sys.argv)>1:(N/'manifest-Codex.json').write_text(json.dumps(files,sort_keys=True,indent=1)+'\n')
    assert doc('manifest')==files
