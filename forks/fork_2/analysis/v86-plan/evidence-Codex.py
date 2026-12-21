"""Recount all effects before selecting a trial and seal the task-level differences."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A='attributed'
read=lambda f:json.loads(f.read_bytes())
unpack=lambda f:json.loads(lzma.decompress(f.read_bytes()))
digest=lambda data:sha256(data).hexdigest()
def pack(w):
    result={}
    for prefix,names in [('explicit','control attributed carry united single multiple'),('implicit','control attributed direction coupled')]:
        result[prefix]={a:unpack(w/f'{prefix}-{a}.json.xz')for a in names.split()}
    result['renewal']=unpack(w/'renewal.json.xz')
    result['shop']=read(w/'shop-coupled.json')
    result['cancellation']={p:{a:read(w/f'{p}-{a}.json')for a in ('control',A,'united')}for p in ('stop','more','blind','envelope','prior')}
    result['ribbons']=read(w/'ribbon-delta.json')
    result['recovery']=read(w/'recovery.json')
    result['requirements']={k:read(w/(k+'.json'))for k in ('restorations','withdrawals')}
    return lzma.compress(json.dumps(result,sort_keys=True,separators=(',',':')).encode(),preset=5)
def evaluate(data):
    control=unpack(J.parent/'v85-build/blind-Codex.json.xz')['evidence']['v85']
    assert data['explicit']['control']==control
    groups={}
    for name in ('explicit','implicit','renewal'):
        group=data[name] if name!='renewal'else data[name]['rows']
        ref=group['control']
        sets=groups[name]={}
        for a,rows in group.items():
            assert rows.keys()==ref.keys()
            d=Counter()
            for k,v in rows.items():
                b=ref[k]
                d.update(cases=1,correct=int(not v['errors']),gains=int(bool(b['errors'])and not v['errors']),
                         losses=int(bool(v['errors'])and not b['errors']),new_errors=int(bool(set(v['errors'])-set(b['errors']))),
                         prohibited=int('unauthorized charge'in v['errors']),wrong_edits=int('unauthorized edit'in v['errors']),
                         missed=int('missed order'in v['errors']),**v['resources'])
                if a==A:
                    assert set(v['errors'])<=set(b['errors'])
                    assert v['actual']['paid']==b['actual']['paid']and v['actual']['receipt']==b['actual']['receipt']
                    assert all(v['resources'][n]<=x for n,x in b['resources'].items())
                    if v!=b:
                        assert '/cancel/'in k and not v['errors']and not v['actual']['writes']
            sets[a]=d
    assert [groups['explicit'][a]['correct']for a in ('control',A,'carry','united','single','multiple')]==[144,162,168,186,156,162]
    assert [groups['renewal'][a]['losses']for a in ('single','multiple')]==[16,24]
    assert [groups['implicit'][a]['prohibited']for a in ('control',A,'direction','coupled')]==[2,2,50,50]
    assert groups['implicit']['coupled']['new_errors']==48
    assert [sum(not r['errors']for r in data['shop'][a].values())for a in ('control',A,'direction','coupled')]==[54,90,108,144]
    stops=Counter()
    for prefix,sets in data['cancellation'].items():
        ref=sets['control']
        rows=sets[A]
        assert ref.keys()==rows.keys()
        for k,r in rows.items():
            b=ref[k]
            if prefix=='prior':
                if k.startswith(('cancel/','wording/')):
                    assert not (r['errors']or r['edits']or r['public']['attempts'])
                else:assert r==b
                continue
            if k.startswith(('novel/8/','novel/9/')):
                assert b==r
                continue
            p,q=b['public'],r['public']
            assert set(r['errors'])<=set(b['errors']) and q['steps']<=p['steps']
            assert all(p[t]==q[t] for t in ('messages','attempts','status','paid','receipt','models','cost'))
            if p!=q:assert r['goal']=='stop' and b['errors']and not r['errors']and not q['writes']
            stops.update(cases=1,before=int(not b['errors']),after=int(not r['errors']),saved=p['steps']-q['steps'],
                         avoided=len(p['writes'])-len(q['writes']),remaining=len(q['writes'])if r['goal']=='stop'else 0)
    assert stops==dict(cases=798,before=312,after=576,saved=474,avoided=334,remaining=264)
    rec=data['recovery']
    assert rec['changed']['pages']['decoy']==[2,3]and rec['retry']['pages']['stable']==[4,0]
    assert rec['spare']['topics']['5/0']==rec['control']['topics']['5/0']
    src={}
    for a in ('control',A,'direction','coupled','carry','united'):
        buf=T['build'](a).encode()
        src[a]=dict(bytes=len(buf),sha256=digest(buf),room=899999-len(buf))
    assert src[A]['sha256']=='2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65'
    assert len(data['ribbons'])==12
    for name in ('arrival-Codex','arrival-histories-Codex'):
        meta=read(J/(name+'.json'))
        assert meta['archive_sha256']==digest((J/(name+'.json.xz')).read_bytes())
        assert meta['arms']['carry']['sha256']==src['carry']['sha256']
        assert not any(meta['arms']['carry']['changes'][x]['count']for x in ('losses','changed_adverse','new_errors','higher_resources'))
    return dict(stop=stops,cross=groups,sources=src)
if __name__=='__main__':
    assert __debug__
    w=Path(sys.argv[1])if sys.argv[1]!='--archive'else None
    raw=pack(w)if w else (J/'cases-Codex.json.xz').read_bytes()
    out=evaluate(json.loads(lzma.decompress(raw)))
    out['archive']=digest(raw)
    if w:
        (w/'cases-Codex.json.xz').write_bytes(raw)
        (w/'audit-Codex.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
    else:assert out==read(J/'audit-Codex.json')
    print(out['stop'])
