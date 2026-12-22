"""Repeat a bound under namespace collisions, partial updates, changing product shapes and linked numbers."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json,re
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K/'measure-Codex.py'))
E,M,H=X['E'],X['M'],X['H']
def main(q,z):
    results={};by={}
    for arm in ('base','combined','proof'):
        m=M['load'](q,arm)
        rows=results[arm]={}
        stats=by[arm]={}
        for kind,n,style,pos in product(('literal','dual','opaque'),(3,4,5),
                  ('single','full','shipment','partial','removed','wrong-owner','changed','mismatch','ambiguous'),('first','last')):
            item=H['I'];need='capacity: at least 4 vu'
            s=H['episode'](m,'Buy a jug with capacity at least 4 vu.')
            s.items[0].musts=[need]
            def reading(n):return dict(literal=f'{n} vu',dual=f'{10*n} tu = {n} vu',opaque=f'{10*n} tu')[kind]
            def feed(row):s.absorb(m._restore(row))
            def pair(n):return dict(capacity=reading(n),finish='smooth')
            other=8-n if n!=4 else 3
            if style in ('changed','partial','removed'):feed(H['card'](attributes=pair(other)))
            attrs=pair(n)
            if style=='single':attrs.pop('finish')
            if style=='partial':attrs.pop('capacity')
            if style=='ambiguous':attrs['capacity']=reading(n)+' or '+reading(other)
            if style=='wrong-owner':
                feed(dict(H['card'](attributes=attrs),item_id='foreign'))
                attrs={'finish':'matte'}
            extra={}
            if style in ('shipment','mismatch'):
                extra['shipping']=dict(capacity=reading(other),mode='ship')
                if style=='shipment':extra['shipping']['cost']='free'
            base=dict(attributes=attrs)
            fields={**base,**extra}if pos=='first'else{**extra,**base}
            if style=='removed':fields={}
            feed(H['card'](**fields))
            expected=None if kind=='opaque'or style in ('partial','wrong-owner','removed','ambiguous')else n>=4
            before=s.review_requirement(item,1,need,{item:1},False)
            raw=s.observed_attrs.get(item)
            # Hypothetical store supplies a current, independently typed product namespace.
            direct=raw.get('capacity')if isinstance(raw,dict)else None
            answer=None
            if direct:
                # A typed binding permits exactly one same-unit quantity, alone or in a single quoted equivalence.
                bound=re.fullmatch(r'.+: at least (\d+) ([A-Za-z]+)',need)
                pairs=[re.fullmatch(r'(\d+) ([A-Za-z]+)',u)for u in direct.split(' = ')]
                if 1<=len(pairs)<=2 and all(pairs)and len({p[2]for p in pairs})==len(pairs):
                    for h in pairs:
                        if h[2]==bound[2]:answer=int(h[1])>=int(bound[1])
            actual={'refuted':True,m.CONFIRMED:False}.get(before['state'])
            key=f'{style}/{kind}/{n}/{pos}'
            rows[key]=dict(input=fields,known=raw,merged=s.detail(item),state=before,actual=actual,expected=expected,typed=answer)
            for k in ('all',style,kind):
                stats.setdefault(k,Counter()).update(n=1,correct=int(actual==expected),unsafe=int(actual is True and expected is not True),
                       conflict=int(actual is False and expected is not False),typed=int(answer==expected))
        print(arm,stats['all'],flush=True)
    E['save'](z,'contexts',results,dict(by=by,programs=json.loads((q/'meta.json').read_bytes())))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
