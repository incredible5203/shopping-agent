"""Count actual instance access for the installed train v126 source. Verify every observed visit against its uninstrumented record."""
from pathlib import Path
import runpy,lzma,json,sys
from collections import Counter
from itertools import zip_longest
J=Path(__file__).resolve().parent
P=J.parent/'v95-plan'
F=J.parent.parent
H=J.parent/'v95-build'
I=runpy.run_path(str(J.parent/'v126-build/implement-Codex.py'))
Q=runpy.run_path(str(J.parent/'v96-plan/decision-Codex.py'))
R=Q['R']
D=R['D']
C=runpy.run_path(str(J.parent/'v94-dependencies/components-Codex.py'))
A=C['R']
pack,sha=D['pack'],D['sha']
source=F/'dist/agent.py'if sys.argv[1:2]==['--installed']else Path(sys.argv[1])
output=Path(sys.argv[2]) if sys.argv[1:2]==['--repeat'] else J
if output!=J and len(sys.argv)>3:source=Path(sys.argv[3])
assert sha(source.read_bytes())==I['PIN']
def visits():
    groups=[]
    category=runpy.run_path(str(J.parent/'v96-plan/overlap-Codex.py'))['category']
    physical=I['read'](Path(sys.argv[2]) if sys.argv[1:2]==['--installed'] else Path(sys.argv[4]) if sys.argv[1:2]==['--repeat']and len(sys.argv)>4 else J.parent/'v110-build/physical-Codex.json')
    axes,scripts,samples={},{},{}
    bad=[]
    failed={}
    counts=Counter()
    def labels(n,c):
        yield 'panel',n
        for key in ('shape','route','ending','mode','policy','kind','interface','script'):
            if key in c:yield key,str(c[key])
        yield 'units',str(sum(c['target'].values())) if 'target'in c else 'unknown'
        yield 'items',str(len(c['target'])) if 'target'in c else 'unknown'
        yield 'dialogue',str(len(c.get('answers',[])))
    changes=D['unpack'](J.parent/'v96-review/pair-Codex.json.xz')
    scope=runpy.run_path(str(J.parent/'v97-build/scope-Codex.py'))
    approved,_=scope['reference']()
    for n,r in scope['rows']().items():changes[n].update(r)
    current=D['unpack'](J.parent/'v99-plan/screen-carry-Codex.json.xz')
    final=D['unpack'](J.parent/'v100-plan/screen-reply-Codex.json.xz')
    released=D['unpack'](J.parent/'v103-plan/screen-scoped-Codex.json.xz')
    renewed=D['unpack'](J.parent/'v104-plan/screen-renew-Codex.json.xz')
    newest=D['unpack'](J.parent/'v102-plan/screen-combined-Codex.json.xz')
    chosen=D['unpack'](J.parent/'v101-plan/screen-combined-Codex.json.xz')
    assert not any(D['unpack'](J.parent/'v105-plan/screen-scoped-Codex.json.xz').values())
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
        b=b|changes.get(n,{})
        assert sha(pack(b))==approved['results'][n]['observed']
        for key,(task,prev,t)in current.get(n,{}).items():
            assert b[key]==prev and cs[key]==task
            b[key]=t
        assert sha(pack(b))==I['read'](J.parent/'v99-build/physical-Codex.json')['panels'][n]['observed']
        if n!='paper':
            for key,(task,prev,t)in final.get(n,{}).items():
                assert b[key]==prev and cs[key]==task
                b[key]=t
        assert sha(pack(b))==I['read'](J.parent/'v100-build/physical-Codex.json')['panels'][n]['observed']
        for key,(task,prev,t)in chosen.get(n,{}).items():
            assert b[key]==prev and cs[key]==task
            b[key]=t
        assert sha(pack(b))==I['read'](J.parent/'v101-build/physical-Codex.json')['panels'][n]['observed']
        for key,(task,prev,t)in newest.get(n,{}).items():
            assert b[key]==prev and cs[key]==task
            b[key]=t
        assert sha(pack(b))==I['read'](J.parent/'v102-build/physical-Codex.json')['panels'][n]['observed']
        for key,(task,prev,t)in released.get(n,{}).items():
            assert b[key]==prev and cs[key]==task
            b[key]=t
        assert sha(pack(b))==I['read'](J.parent/'v103-build/physical-Codex.json')['panels'][n]['observed']
        for key,(task,prev,t)in renewed.get(n,{}).items():
            assert b[key]==prev and cs[key]==task
            b[key]=t
        assert sha(pack(b))==I['read'](J.parent/'v104-build/physical-Codex.json')['panels'][n]['observed']
        assert physical['panels'][n]['observed']==sha(pack(b))
        if n in D['panels']:
            for k,c in sorted(cs.items()):
                r=b[k]
                group=category(c,r)
                counts[group]+=1
                for axis,value in labels(n,c):
                    axes.setdefault(axis,{}).setdefault(value,Counter())[group]+=1
                if group=='correct':continue
                tag=n+'/'+c['script']
                scripts.setdefault(group,Counter())[tag]+=1
                row=dict(group=group,script=tag,request=c['request'],answers=c.get('answers'),result=r['result'],
                         expected=c['expected'],attempts=len(r['attempts']),steps=len(r['actions']),actions=r['actions'])
                bad.append((n,k,group))
                failed.setdefault(n,{})[k]=[c,r]
                samples.setdefault(group+'/'+tag,row)
        field='policy'if n in extra else'script'
        keys=set(sorted(cs)[::73])
        for script in {v[field]for v in cs.values()}:
            keys.add(next(k for k in sorted(cs)if cs[k][field]==script))
        if n in ('stress','extension'):keys.update(k for k in cs if cs[k]['policy'] in ('conflicting','fee_bool'))
        groups.append([(n,k,m,cs[k],dict(selected=b[k]))for k in sorted(keys)])
    assert counts['correct']==34624 and sum(counts.values())==34640 and len(bad)==16
    if output==J:(J/"cases-Codex.json.xz").write_bytes(lzma.compress(pack(failed),preset=3))
    raw=lzma.compress(pack(dict(failures=bad,examples=samples)),preset=3)
    (output/'residual-Codex.json.xz').write_bytes(raw)
    (output/'residual-Codex.json').write_text(json.dumps(dict(program=I['PIN'],archive=sha(raw),classes=counts,axes=axes,histories=scripts),indent=1,sort_keys=True)+'\n')
    print(counts,flush=True)
    deck=[v for group in zip_longest(*groups)for v in group if v]
    pair=get()
    changes={}
    for n,k,visit,c,expected in deck:
        t=json.loads(pack(visit(pair,c)))
        old=expected['selected']
        if t==old:continue
        assert dict(old,frames=t['frames'],attempts=t['attempts'])==t
        for before,after in zip(old['attempts'],t['attempts'],strict=True):
            if before!=after:
                assert dict(before,pay_veto=after['pay_veto'])==after and not after['dispatched']
        changes.setdefault(n,{})[k]=[c,old,t]
        expected['selected']=t
    (output/'profile-changes-Codex.json.xz').write_bytes(lzma.compress(pack(changes),preset=3))
    return deck
def get(*_):return R['N']['H']['FIX']['load'](str(source))
if __name__=='__main__':
    A['G']['pair']=get
    g=A['graph']['index'](source.read_text())
    A['graph']['read']=lambda:g
    ts=output/'trace-Codex.json.xz'
    dst=output/'components-Codex.json'
    if '--check'not in sys.argv:
        deck=visits()
        fields={k.split('.',1)[1]for k in g['fields']if k.startswith('Loom.')}
        data=dict(order=[n+'/'+k for n,k,*_ in deck],runs=dict(selected=A['trace'](J,'selected',deck,fields)))
        ts.write_bytes(lzma.compress(pack(data),preset=3))
        ts.with_suffix('').write_text(json.dumps(A['report'](data),sort_keys=True,indent=1)+'\n')
        rows=C['collect'](J,deck,g,'selected')
        dst.write_text(json.dumps(dict(selected=dict(rows=rows,summary=C['summarize'](rows))),sort_keys=True,indent=1)+'\n')
    assert A['report'](D['unpack'](ts))==I['read'](ts.with_suffix(''))
    c=I['read'](dst)['selected']
    assert C['summarize'](c['rows'])==c['summary']
    print(c['summary'])
