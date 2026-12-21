"""Count actual instance access for the numbered source. Verify every observed visit against its uninstrumented record."""
from pathlib import Path
import runpy,lzma,json,sys
from itertools import zip_longest
J=Path(__file__).resolve().parent
P=J.parent/'v95-plan'
F=J.parent.parent
H=J.parent/'v95-build'
I=runpy.run_path(str(J.parent/'v96-build/implement-Codex.py'))
Q=runpy.run_path(str(J.parent/'v96-plan/decision-Codex.py'))
R=Q['R']
D=R['D']
C=runpy.run_path(str(J.parent/'v94-dependencies/components-Codex.py'))
A=C['R']
pack,sha=D['pack'],D['sha']
source=F/'agent_v96.py'
assert sha(source.read_bytes())==I['PIN']
def visits():
    groups=[]
    decision=I['read'](J.parent/'v96-plan/decision-Codex.json')
    X=Q['X']
    X['control'].__globals__.update(before=D['unpack'](P/'decision-Codex.json.xz'),modified=D['unpack'](H/'changes-Codex.json.xz'))
    folder=J.parent/'v96-plan'
    earlier=D['unpack'](folder/'full-Codex.json.xz')
    updates=D['unpack'](folder/'decision-Codex.json.xz')
    extra=Q['B']['decks']()|dict(limits=(R['visit'],Q['L']['cases']()),fees=(Q['K']['visit'],Q['K']['cases']()))
    previous=D['unpack'](folder/'limits-Codex.json.xz')
    for n in list(D['panels'])+['beacon']+list(extra):
        if n in extra:
            m,cs=extra[n]
            r=D['unpack'](folder/'scope-Codex.json.xz')if n=='fees'else previous[n]
            b=r['base95']|r['scope96'if n=='fees'else'guard96']|updates.get(n,{})
        else:
            m,cs,b=X['control'](n)
            b=b|earlier[n]
        info=decision['results'][n]
        assert sha(pack(cs))==info['inputs'] and sha(pack(b))==info['target']
        field='policy'if n in extra else'script'
        keys=set(sorted(cs)[::73])
        for script in {v[field]for v in cs.values()}:
            keys.add(next(k for k in sorted(cs)if cs[k][field]==script))
        if n in ('stress','extension'):keys.update(k for k in cs if cs[k]['policy'] in ('conflicting','fee_bool'))
        groups.append([(n,k,m,cs[k],dict(terms96=b[k]))for k in sorted(keys)])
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
        data=dict(order=[n+'/'+k for n,k,*_ in deck],runs=dict(terms96=A['trace'](J,'terms96',deck,fields)))
        ts.write_bytes(lzma.compress(pack(data),preset=3))
        ts.with_suffix('').write_text(json.dumps(A['report'](data),sort_keys=True,indent=1)+'\n')
        rows=C['collect'](J,deck,g,'terms96')
        dst.write_text(json.dumps(dict(terms96=dict(rows=rows,summary=C['summarize'](rows))),sort_keys=True,indent=1)+'\n')
    assert A['report'](D['unpack'](ts))==I['read'](ts.with_suffix(''))
    c=I['read'](dst)['terms96']
    assert C['summarize'](c['rows'])==c['summary']
    print(c['summary'])
