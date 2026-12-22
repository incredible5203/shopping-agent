"""Measure a conservative pre-edit fee hold against the existing seller oracle."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
P=J.parent/'v104-plan'
E=runpy.run_path(str(J/'edits-Codex.py'))
read,pack,sha=[E[k]for k in ('read','pack','sha')]
def experiment(q):
    f=P/'shipping-Codex.py'
    s=f.read_text().split('    assert data[')[0]+'    return dict(cases=cases,rows=data)\n'
    env=dict(__file__=str(f))
    exec(compile(s,'delivery','exec'),env)
    with TemporaryDirectory()as tmp:
        root=Path(tmp)
        (root/'arms').mkdir()
        m={}
        for n,b in E['trials']((q/'arms/guard.py').read_text()):
            if n=='fixed':continue
            (root/f'arms/{n}.py').write_text(b)
            m[n]=dict(sha256=sha(b.encode()))
        (root/'meta.json').write_bytes(pack(m))
        data=env['study'](root)
        data['sources']=m
        return lzma.compress(pack(data),preset=3)
def stats(raw):
    x=runpy.run_path(str(P/'shipping-Codex.py'))
    ref=x['D']['unpack'](P/'recheck-Codex.json.xz')
    d=json.loads(lzma.decompress(raw))
    assert d['cases']==ref['cases']and d['rows']['guard']==ref['rows']['renew']
    assert all(v['sha256']==read(J/'edits-Codex.json')['programs'][a]for a,v in d['sources'].items())
    results={}
    for n,g in d['rows'].items():
        r=x['C']['score']({'fee':d['cases']},{'fee':ref['rows']['renew']},{'fee':g})
        results[n]=r
        print(n,[(k,y['correct'],y['lost'],y['new'],y['charges'],y['forbidden_ops'])for k,y in r.items()if k=='all'or k.startswith('fee/conditional')])
    return dict(archive=sha(raw),stats=results)
if __name__=='__main__':
    dst=J/'delivery-Codex.json.xz'
    if len(sys.argv)>1:
        raw=experiment(Path(sys.argv[1]))
        info=stats(raw)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
    assert stats(dst.read_bytes())==read(dst.with_suffix(''))
