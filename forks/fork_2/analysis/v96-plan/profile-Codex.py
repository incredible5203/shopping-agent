"""Count actual instance access for the numbered source. Verify every observed visit against its uninstrumented record."""
from pathlib import Path
import runpy,lzma,json,sys
from itertools import zip_longest
J=Path(__file__).resolve().parent
P=J.parent/'v95-plan'
F=J.parent.parent
H=J.parent/'v95-build'
I=runpy.run_path(str(H/'implement-Codex.py'))
R=runpy.run_path(str(P/'residual-Codex.py'))
D=R['D']
W=runpy.run_path(str(H/'beacon-Codex.py'))
C=runpy.run_path(str(J.parent/'v94-dependencies/components-Codex.py'))
A=C['R']
pack,sha=D['pack'],D['sha']
source=F/'agent_v95.py'
assert sha(source.read_bytes())==I['PIN']
def visits():
    groups=[]
    deltas=D['unpack'](P/'decision-Codex.json.xz')
    for n,v in D['unpack'](H/'changes-Codex.json.xz').items():deltas[n]['bound95'].update(v)
    for n in list(D['panels'])+['residual','beacon']:
        if n=='residual':m,cs,b=R['visit'],R['cases'](),D['unpack'](P/'residual-Codex.json.xz')['bound95']
        elif n=='beacon':m,cs,b=W['visit'],W['cases'](),D['unpack'](H/'beacon-Codex.json.xz')['proof95']
        else:
            m,cs,b=D['reference'](n)
            b=b|deltas[n]['bound95']
        keys=set(sorted(cs)[::73])
        for script in {v['script']for v in cs.values()}:
            keys.add(next(k for k in sorted(cs)if cs[k]['script']==script))
        if n=='residual':keys.update(sorted(cs)[1::9])
        groups.append([(n,k,m,cs[k],dict(proof95=b[k]))for k in sorted(keys)])
    return [v for group in zip_longest(*groups)for v in group if v]
def get(*_):return R['N']['H']['FIX']['load'](str(source))
if __name__=='__main__':
    A['G']['pair']=get
    g=A['graph']['index'](source.read_text())
    A['graph']['read']=lambda:g
    ts=J/'trace-Codex.json.xz'
    dst=J/'components-Codex.json'
    if '--check'not in sys.argv:
        deck=visits()
        fields={k.split('.',1)[1]for k in g['fields']if k.startswith('Loom.')}
        data=dict(order=[n+'/'+k for n,k,*_ in deck],runs=dict(proof95=A['trace'](J,'proof95',deck,fields)))
        ts.write_bytes(lzma.compress(pack(data),preset=3))
        ts.with_suffix('').write_text(json.dumps(A['report'](data),sort_keys=True,indent=1)+'\n')
        rows=C['collect'](J,deck,g,'proof95')
        dst.write_text(json.dumps(dict(proof95=dict(rows=rows,summary=C['summarize'](rows))),sort_keys=True,indent=1)+'\n')
    assert A['report'](D['unpack'](ts))==I['read'](ts.with_suffix(''))
    c=I['read'](dst)['proof95']
    assert C['summarize'](c['rows'])==c['summary']
    print(c['summary'])
