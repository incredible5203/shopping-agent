"""Recount all approval trials and compact paired comparisons without rerunning the agents."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import lzma,json,runpy,sys
J=Path(__file__).parent
C=runpy.run_path(str(J/'customers-Codex.py'))
A=C['A']
def digest(b):return sha256(b).hexdigest()
def load(root,name):
    f=root/(name+'-Codex.json')
    report=json.loads(f.read_bytes())
    raw=Path(str(f)+'.xz').read_bytes()
    assert digest(raw)==report['archive']
    return report,json.loads(lzma.decompress(raw))
def account(rows):
    tally=Counter()
    for r in rows.values():
        tally.update(r['resources'])
        tally['passes']+=int(not r['errors'])
        tally['valid_orders']+=int(r['end']=='buy' and not r['errors'])
        tally['wrong_edits']+=int('unauthorized edit' in r['errors'])
        tally['forbidden']+=int('unauthorized charge' in r['errors'])
    return dict(tally)
def check(root,name,source):
    stats,data=load(root,name)
    specs,arms=data['specs'],data['rows']
    assert len(specs)==stats['contracts'] and len(list(specs)[::-19])==stats['repeats']
    assert set(arms)==set(stats['arms'])
    for a,v in arms.items():
        assert set(specs)==set(v)
        if a=='adjacent':s=runpy.run_path(str(J/'adjacent-Codex.py'))[a](source)
        elif a in ('number','both'):
            s=runpy.run_path(str(J/'numbers-Codex.py'))['program'](source if a=='number' else C['T']['patch'](source))
        else:s=C['T']['variant'](source,a)
        counts=C['W']['summarize'](v)
        counts.update(size=len(s.encode()),sha256=digest(s.encode()),correct_orders=account(v)['valid_orders'],
            changes=A['comparison'](arms['base'],v,specs))
        assert stats['arms'][a]==counts,(name,a)
        if a in ('joint','adjacent','number','both'):
            for k in ('losses','changed_adverse','new_errors','higher_resources'):assert not counts['changes'][k]['count']
            for k,record in v.items():
                base=arms['base'][k]
                assert base['resources']==record['resources']
                assert base['actual']['writes']==record['actual']['writes']
                if not base['errors']:assert base['calls']==record['calls']
    return data
def main(root,source):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert digest(source.read_bytes())==C['PIN']
    base=source.read_text()
    cross,deltas=load(root,'cross-payment')
    if (J/'trials-Codex.py').exists():
        build=runpy.run_path(str(J/'trials-Codex.py'))['build']
        for arm,pin in cross['programs'].items():assert digest(build(arm).encode())==pin
    assert set(cross['suites'])=={'weaving','dialogue','fresh','numbers'}
    for suite,metrics in cross['suites'].items():
        data=check(root,suite,base)
        specs,arms=data['specs'],data['rows']
        if suite!='numbers':
            br=check(root,'bridge-'+suite,base)
            assert br['specs']==specs
            for arm in ('base','joint'):assert br['rows'][arm]==arms[arm]
            print(suite,'adjacent vs joint',A['comparison'](arms['joint'],br['rows']['adjacent'],specs)['gains'])
        else:
            for a,b in [('number','base'),('both','joint')]:
                for k,r in arms[a].items():
                    assert r==arms[b]['digits/'+k.split('/',1)[1]],(a,k)
            for a,v in arms.items():
                for typ in ('words','digits'):
                    group={k:r for k,r in v.items() if k.startswith(typ+'/')}
                    print(suite,a,typ,account(group))
        assert set(metrics)==set(cross['programs'])=={'slim','pay','edit','together'}
        compact={}
        for a,saved in metrics.items():
            ref=arms['joint' if a in ('pay','together') else 'base']
            diff=deltas.pop(suite+'-'+a,{})
            assert all(ref[k]!=v for k,v in diff.items())
            v=compact[a]=ref|diff
            c=A['comparison'](arms['base'],v,specs)
            d=A['comparison'](ref,v,specs)
            assert saved==dict(total=len(v),totals=account(v),changed_from_reference=len(diff),versus_base=c,versus_paired=d)
            for key in ('new_errors','changed_adverse','higher_resources','losses'):
                assert not c[key]['count'] and not d[key]['count'],(suite,a,key)
            if a in ('slim','pay'):assert not diff
            for k,r in diff.items():
                assert ref[k]['actual']['paid']==r['actual']['paid']
                assert ref[k]['actual']['receipt']==r['actual']['receipt']
            print(suite,a,'passes',saved['totals']['passes'],'changed rows',len(diff),'extra rescues',d['gains'])
    assert not deltas
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
