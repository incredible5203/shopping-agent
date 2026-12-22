"""Bind the historical runners to the new program without changing seller or shopper fixtures."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
V=A/'v97-build'
I=runpy.run_path(str(J/'implement-Codex.py'))
q=Path(sys.argv[1])
h=q/'retained-scale109'
h.mkdir(exist_ok=True)
(h/'arms').mkdir(exist_ok=True)
F=I['F']
files={'base93':F/'agent_v93.py','base96':F/'agent_v96.py','base97':F/'agent_v97.py','base98':F/'agent_v98.py','base99':F/'agent_v99.py','base100':F/'agent_v100.py','base101':F/'agent_v101.py','base102':F/'agent_v102.py','base103':F/'agent_v103.py','base104':F/'agent_v104.py','base105':F/'agent_v105.py','base106':F/'agent_v106.py','base107':F/'agent_v107.py','base108':F/'agent_v108.py','scale109':q/'arms/scale109.py'}
meta=I['read'](q/'sources.json')
for name,f in files.items():
    raw=f.read_bytes()
    meta['trials'][name]=dict(bytes=len(raw),sha256=I['sha'](raw),room=899999-len(raw))
    if name!='scale109':(q/'arms'/(name+'.py')).write_bytes(raw)
assert meta['trials']['scale109']==I['META']
for p in (q,h):(p/'sources.json').write_text(json.dumps(meta,sort_keys=True))
for name in ('v73','u72','u58','base','c','scale109'):
    f=q/'arms'/(name+'.py')
    assert I['sha'](f.read_bytes())==meta['trials'][name]['sha256']
    (h/'arms'/f.name).write_bytes(f.read_bytes())
d=q/'history-driver'
d.mkdir(exist_ok=True)
def bind(inp,out,edits):
    body=inp.read_text()
    for old,new in edits:
        assert old in body,(inp,old)
        body=body.replace(old,new)
    out.write_text(body)
bind(A/'v74-plan/history-Codex.py',d/'history.py',[("p=Path('forks/fork_2/analysis/v59-plan')","p=Path(sys.argv[3])")])
bind(A/'v59-plan/regression-Codex.sh',d/'regression-Codex.sh',[('"$P/controls-Codex.py"',str(d/'controls-Codex.py')),('run_study matrix "$CK"','run_study matrix '+str(J/'matrix-Codex.py'))])
for n in ('controls','dependencies','studies'):
    file=n+'-Codex.py'
    edits=[('J=Path(__file__).resolve().parent','J=Path('+repr(str(J))+').resolve()'),('pair97','scale109')]
    if n=='dependencies':edits.extend([('terms96.py','close108.py'),("A/'v96-build/outdoor-Codex.json'","A/'v108-build/outdoor-Codex.json'")])
    if n=='studies':edits.extend([('3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288',I['PIN']),('bytes=899879,sha256=pin,room=120','bytes=899719,sha256=pin,room=280')])
    bind(V/file,d/file,edits)
p=A/'v85-plan/recorded-Codex.py'
s=p.read_text()
line,=[k for k in s.splitlines()if k.startswith('G=runpy')]
bind(p,q/'recorded.py',[(line,f"G=dict(pin=runpy.run_path('{J}/implement-Codex.py')['BASE'],build=runpy.run_path('{d}/studies-Codex.py')['frozen_source'])"),('agent_v84.py','agent_v108.py')])

p=d/'dependencies-Codex.py'
body=p.read_text()
start=body.index('    planned=json.loads')
end=body.index("    (root/'outdoor-control",start)
body=body[:start]+"""    audit=json.loads(lzma.decompress((A/'v109-plan/scaled-Codex.json.xz').read_bytes()))
    def subset(rows):return {k[9:]:v for k,v in rows.items()if k.startswith('original/')}
    assert original==subset(audit['base'])
    assert observed==original|subset(audit['delta']['scale'])
    detail=C['compare'](observed,original)
    t=detail['by']['total']
    assert t==I['read'](A/'v109-plan/screen-scale-Codex.json')['results']['outdoor']['price_changes']
    assert len(detail['changes'])==32 and detail['flags']==dict(gain=list(detail['changes']))
"""+body[end:]
p.write_text(body)
