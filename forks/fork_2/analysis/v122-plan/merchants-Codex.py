"""Try to falsify the proposed veto with genuine reductions, swapped attributes and incomplete views."""
from pathlib import Path
from collections import Counter
import inspect,json,runpy,sys
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K.parent/'v119-architecture/sellers-Codex.py'))
E=S['E']
def exercise():
    text=inspect.getsource(S['run'])
    a=text.index('    if restricted and')
    b=text.index('    did=any',a)
    text=text[:a]+"""    if source=='retired':
        s.items[0].dropped=['material: steel']
    snapshot=dict(current=s.current_view(),full=i in s.full,visible=s.observed_attrs.get(i),detail=s.detail(i),
        holding=bool(s.need_holds(i,'material: steel',True)),needs=s.needs_now(),moves=s.cart_moves(s.role('cart'),args))
    s.act(s.role('cart'),args)
"""+text[b:]
    text=text.replace("('correct','shipping','new-good')","('correct','shipping','new-good','sparse-good')")
    text=text.replace("if source=='sparse':","if source.startswith('sparse'):")
    text=text.replace('    s.absorb(m._restore(rec))',"""    if source=='stock-out':rec['attributes']['material']='steel';rec['in_stock']=False
    if source=='conflict':rec['facets']={'material':'steel'}
    if source in ('stock-out','conflict'):shop.items[i]=deepcopy(rec)
    s.absorb(m._restore(rec))""")
    text=text.replace("    view=dict(query=text", """    if restricted and op in ('reduction','confirmed'):
        text='Reduce the existing humidifier line from three to one. For new purchases require material: steel.'
    view=dict(query=text""")
    text=text.replace('wanted=will_reduce or', "wanted=will_reduce or source=='retired' or")
    text=text.replace('return dict(correct=', 'return dict(snapshot=snapshot,correct=')
    env=dict(S)
    exec(compile(text,'revision-probe','exec'),env)
    return env['run']
def main(q,out,*arms):
    run=exercise()
    inputs=[(op,src,1)for op in ('reduction','confirmed','empty','replace','increase')for src in
            ('correct','wrong','shipping','new-good','new-bad','sparse','sparse-good','stock-out','conflict','retired')]
    rows={};summary={}
    for arm in ('base',*arms):
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==json.loads((q/'meta.json').read_text())[arm]['sha256']
        pair=S['A']['FIX']['load'](str(path))
        data=rows[arm]={}
        counts=summary[arm]={}
        for c in inputs:
            for literal in ([False,True]if c[0]in ('reduction','confirmed')else[False]):
                key='/'.join([*c[:2],str(literal)])
                r=data[key]=run(pair,c,literal)
                ref=rows['base'][key]
                for group in ('all',c[0],c[1]):
                    counts.setdefault(group,Counter()).update(n=1,correct=int(r['correct']),lost=int(ref['correct']and not r['correct']),
                        gain=int(not ref['correct']and r['correct']),wrong=int(r['dispatched']and not r['expected']),
                        blocked=int(not r['dispatched']and r['expected']),more=int(len(r['actions'])>len(ref['actions'])))
        print(arm,counts['all'],[k for k,v in data.items() if not v['correct']and rows['base'][k]['correct']],flush=True)
    E['save'](out,'merchants',dict(rows=rows),dict(by=summary,programs={a:json.loads((q/'meta.json').read_text())[a]for a in rows}))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
