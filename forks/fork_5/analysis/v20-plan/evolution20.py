"""Successive search pages with a fixed request and independently assigned shelf labels."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core20 import SOURCE, ex, save, read, normalize, Counter, sha
import transfer

# The product group is part of the store fixture. A missing label has no evidenced owner.
FAMILIES = {
    'stage': (('Sheet Music','Tuning Forks'),('arrangement','pitch'),('strings','concert')),
    'trail': (('Trail Compasses','Climbing Ropes'),('needle','braid'),('magnetic','woven')),
}
CASES = ('clean','class-enum','alias','switch','currency','status','routing','vendor',
         'swapped-brand','brand-enum','opaque','missing')
PHASES = ('one','mixed','boundary','sparse','restored','moved')
PAGES = ((0,1),(2,3),(4,),(5,6),(4,5,6),(1,))
MAPPING = (0,0,1,0,0,1,0)


def one(a,family,case,single,reverse):
    labels,features,values = FAMILIES[family]
    wanted = labels[:1] if single else labels
    q = transfer.init(a.Loom,[dict(ref='dummy-823',list_price=7,line_count=1)],unit='EUR')
    q.rows.clear()
    q.items = []
    q.roles['search'] = 'discover'
    q.request = 'Buy one from each of these sections. ' + ' and '.join(wanted) + '.'
    q.items_of_brief({'items':[dict(name=label,shelf=label,quantity=1,musts=[]) for label in wanted]})
    column = dict(alias='product_section',opaque='zoneName').get(case,'category')
    props = {'terms':dict(type='string')}
    if case=='class-enum':props[column] = dict(type='string',enum=list(labels))
    if case=='routing':props['channel'] = dict(type='string',enum=['local','express'])
    if case=='brand-enum':props['brand'] = dict(type='string',enum=list(labels))
    q.schemas['discover'] = dict(type='object',properties=props,additionalProperties=False)
    observed = {}
    seen = set()
    states = {}
    for phase,indices in zip(PHASES,PAGES):
        rows = []
        for i in indices:
            owner = 1 if phase=='moved' else MAPPING[i]
            ident = f'YX-{710+i}'
            seen.add(ident)
            row = dict(ref=ident,title=f'{family} article {520+i}',list_price=12+i,stock=4)
            if case!='missing' and phase not in ('boundary','sparse'):
                field = 'product_section' if case=='switch' and phase!='one' else column
                row[field] = labels[owner]
                observed[ident] = owner
            if case in ('currency','missing'):row['currency']='AUD'
            if case=='status':row['status']='ready'
            if case=='routing':row['channel']='local'
            if case=='vendor':row['merchant']='Highland Cooperative'
            if case in ('swapped-brand','brand-enum'):row['brand']=labels[1-owner]
            row['features'] = {features[owner]:values[owner], 'edition':('bronze','jade')[i%2]}
            if reverse:row = dict(reversed(list(row.items())))
            rows.append(row)
        before = q.rows_rev
        q.env.step += 1
        q.absorb({'listings':rows[::-1] if reverse else rows})
        assert set(q.rows)==set(q.full)==set(q.seen_order)==seen and q.rows_rev==before+1
        chosen = q.category_key()
        groups = [sorted(q.item_ids(n+1)) for n in range(len(wanted))]
        expected = [sorted(i for i,owner in observed.items() if owner==n) for n in range(len(wanted))]
        wrong = [[i for i in ids if i not in expected[n]] for n,ids in enumerate(groups)]
        lost = [[i for i in ids if i not in groups[n]] for n,ids in enumerate(expected)]
        table = sorted((label,name,count) for label,name,count,_ in q.key_table() if name in features)
        expected_table = sorted((label,features[n],len(expected[n])) for n,label in enumerate(wanted) if expected[n])
        # Every page has two real attributes on each row. Neither the title nor a metadata
        # column supplies evidence for assigning an unidentified item to a requested shelf.
        memo='category'
        if memo not in q.key_memo:
            wanted=tuple(i.shelf for i in q.items)
            memo=next(k for k in q.key_memo if isinstance(k,tuple) and k[0] in ('category','cat')
                      and not k[1] and k[2]==wanted)
        assert chosen==q.category_key() and q.key_memo[memo][0]==q.rows_rev
        states[phase] = dict(column=chosen,groups=groups,expected=expected,wrong=sum(map(len,wrong)),
                             lost=sum(map(len,lost)),table=table,expected_table=expected_table,
                             grouped=groups==expected,attributed=table==expected_table,
                             opposite=any(label in labels and name!=features[labels.index(label)] for label,name,n in table))
    assert not any(e['kind'] in ('crash','soft_crash') for e in q.trace)
    return states


def run(code):
    a = ex.load(code)
    return normalize({'/'.join([family,case,'single' if single else 'two','reverse' if reverse else 'original']):
                      one(a,family,case,single,reverse)
                      for family in FAMILIES for case in CASES for single in (True,False) for reverse in (False,True)})


def metrics(data):
    agg = {}
    for key,phases in data.items():
        assert set(phases)==set(PHASES)
        for phase,v in phases.items():
            for kind in ('all','case/'+key.split('/')[1],'phase/'+phase):
                row=agg.setdefault(kind,Counter())
                row.update(n=1,exact=int(v['grouped']),table=int(v['attributed']),opposite=int(v['opposite']),
                           wrong=int(v['wrong']>0),lost=int(v['lost']>0))
    return normalize(agg)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    data=run(SOURCE.decode())
    result=dict(sha256=sha(SOURCE),metrics=metrics(data),cases=data)
    if sys.argv[1:]:save('evolution20.json',result)
    assert result==read('evolution20.json')
    print(len(data),result['metrics']['all'])
