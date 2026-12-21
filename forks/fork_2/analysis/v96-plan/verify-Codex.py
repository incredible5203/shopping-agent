"""Verify the frozen baseline, reconstruct the trial and enforce the per-panel decision."""
from pathlib import Path
import ast,io,sys,runpy,tokenize,json,lzma,subprocess,tempfile
from collections import Counter
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
Q=runpy.run_path(str(J/'decision-Codex.py'))
T,D,K,X,L,B,read,sha=[Q[k]for k in ('T','D','K','X','L','B','read','sha')]
F=J.parent.parent
freeze='3a6bbbd816dc25f343ca49c92a8f34e3cedb388d'
pin='16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740'
def doc(n):return read(J/(n+'-Codex.json'))
def assemble():
    assert sys.version_info[:2]==(3,12)and __debug__ and sys.flags.isolated
    for name in ('agent_v95.py','agent_v95.json','dist/gate-v95.json','agent.py','dist/agent.py'):
        raw=subprocess.check_output(['git','show',freeze+':'+str(F/name)])
        if name.endswith('.py'):assert raw==T['raw']
        if 'v95'in name or '--installed'in sys.argv:assert (F/name).read_bytes()==raw
    assert read(F/'agent_v95.json')['build_commit']=='359e52e1a2aec95f3e1e6e1a3d2bf44fe3b918fd'
    assert doc('graph')['source']==T['I']['PIN']
    assert doc('graph')['fields']==602 and doc('flow')['counts']['loads']==44796
    assert doc('trace')['coverage']['proof95']['observed']==295
    assert len((J/'conditional-Codex.tsv').read_text().splitlines())==41
    assert len(lzma.decompress((J/'variables-Codex.tsv.xz').read_bytes()).splitlines())==19061
    with tempfile.TemporaryDirectory()as root:
        q=Path(root)
        (q/'arms').mkdir()
        joined=runpy.run_path(str(J/'revised-Codex.py'))['revised']('joined')
        assert T['meta'](joined)==doc('revised')['joined']
        bounded=B['build'](joined,'bounded')
        assert T['meta'](bounded)==doc('boundary')['programs']['bounded']
        guard=L['variant'](bounded,'guard96')
        assert T['meta'](guard)==doc('candidates')['guard96']
        split=K['adjust'](guard,'scope96')
        (q/'arms/scope96.py').write_text(split)
        final=Q['source'](q)
    assert T['meta'](final)==doc('decision')['program']==dict(bytes=899480,room=519,sha256=pin)
    tree=ast.parse(final)
    assert not any(isinstance(n,ast.Expr)and isinstance(n.value,ast.Constant)and isinstance(n.value.value,str)for n in ast.walk(tree))
    assert not any(t.type==tokenize.COMMENT for t in tokenize.generate_tokens(io.StringIO(final).readline))
    tags=T['I']['decorators']
    selected=tags(final.encode())
    original=tags(T['raw'])
    assert all(selected[k]==v for k,v in original.items())
    assert {k[1]for k in selected.keys()-original.keys()}=={'condition_hold','block_reason','free_shipping'}
    print('Reconstructed trial',pin,flush=True)
def verify():
    for f in J.glob('*.json.xz'):
        meta=read(f.with_suffix(''))
        if 'archive'in meta:assert sha(f.read_bytes())==meta['archive'],f
        else:assert sha(lzma.decompress(f.read_bytes()))==meta['sha256'],f
    overlap=runpy.run_path(str(J/'overlap-Codex.py'))
    view=doc('overlap')
    assert view['frozen']==sha(T['raw']) and view['trial']==pin
    rows=D['unpack'](J/'overlap-Codex.json.xz')
    assert set(rows)==set(D['panels'])
    assert view==dict(frozen=view['frozen'],trial=pin,archive=view['archive'],**overlap['summarize'](rows))
    d=doc('decision')
    Q['validate'](d)
    t=d['primary']
    assert (t['n'],t['correct'],t['gains'],t['charges'],t['forbidden'],t['missed'],t['valid'])==(34640,33076,352,1284,464,144,10528)
    g=view['groups']['all']
    assert t['charges']==g['payment_only']+g['payment_other_write']+g['edit_payment']-g['repaired']
    assert t['forbidden']==g['edit_payment']+g['edit_only']
    assert t['n']-t['correct']==t['charges']+g['edit_only']+g['miss']+g['tracking']+g['retry']
    assert (t['steps'],t['attempts'])==(167560,212093)
    assert len(d['results'])==30
    for g,v in d['results'].items():
        if g in ('outdoor','cards'):
            r=doc('full')['results'][g]['all']
            assert not any(r.get(k)for k in ('new','loss','calls','models','protected','contacts','false_reason'))
            assert v['equal']
        else:
            assert not any(v['stats']['all'].get(k)for k in ('lost','new','contacts','local','extra','harmful','sent')),g
    for g,n,w,sales,unfinished in [('stress',576,552,192,12),('extension',1216,1192,192,12),('held',512,512,384,0),('limits',768,768,256,0),('fees',704,704,320,0)]:
        r=d['results'][g]['stats']['all']
        assert (r['n'],r['correct'],r['valid'],r['unfinished'],r['charges'])==(n,w,sales,unfinished,0)
    assert doc('stress')['results']['fee']['all']['lost']==24
    assert doc('boundary')['results']['held']['bounded']['all']['lost']==64
    assert doc('scope')['results']['guard96']['all']['lost']==320
    assert doc('guards')['immediate']==32 and doc('guards')['turn_block']==24
    for n in ('fees','limits','extension','held','stress'):
        assert d['results'][n]['changes']==(64 if n=='fees'else 0)
    s=doc('mixed')['results']
    assert s['rows']==1097 and len(s['groups'])==28 and s['paired']==3291
    assert len(s['schedules'])==3 and len(set(s['schedules']))==1
    print('Verified v95 and the v96 decision. No installation.')
if __name__=='__main__':
    if '--records'not in sys.argv:assemble()
    if '--assembly'not in sys.argv:verify()
