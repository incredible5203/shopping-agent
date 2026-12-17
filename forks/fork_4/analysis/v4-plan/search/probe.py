"""Stop at the first proposed shop operation. Keep ownership and coverage observations."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'v3-plan'
sys.path.insert(0,str(OLD/'cart'))
import check_cart as cart
from basket import EXTRA
apply=runpy.run_path(str(HERE/'trial.py'))['apply']
V3='f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7'


def exercise(a):
    rows={}
    for key in ('category','department','shelf','aisle'):
        for case in ('complete','missing_other','missing_active','only_one','blank_other','blank_active',
                     'no_room','other_goal','shared','exclusive','different_label','numbers',
                     'other_metadata','missing_price','one_word','two_lines','changed_terms','all_blank',
                     'title_is_label','label_on_other_store'):
            q,_=cart.seeded(a)
            q.max_steps=64
            q.env.step=63 if case=='no_room' else 1
            q.brief['pick']='most' if case=='other_goal' else 'cheapest'
            tool='Look'
            q.roles['search']=tool
            schema=cart.check.tool(tool,**{key:'string','max_price':'integer'})['function']['parameters']
            if case=='shared':
                q.roles['cart']=tool
                schema['properties']['mode']=dict(type='string',enum=['browse','add'])
                schema['required']=['mode']
            if case=='exclusive':
                q.roles['search']='Find'
                q.roles['cart']=tool
            q.schemas={tool:schema}
            label='mugs'
            for i,r in q.rows.items():
                cat=r.pop('category')
                if case in ('title_is_label','label_on_other_store'):
                    # The prior browse returned literal group names in title. One row also
                    # carries a separate seller taxonomy with a similar argument name.
                    r['title']=cat
                    if i==EXTRA:
                        r[key]='accessories'
                    if case=='label_on_other_store' and i==cart.SKU:
                        r[key]='gifts'
                    continue
                if case in ('different_label','numbers','other_metadata','all_blank'):
                    r['family']=cat
                    if case=='numbers':
                        r[key]=100
                    if case=='other_metadata' and i!=cart.SKU:
                        r[key]='accessories'
                    if case=='all_blank':
                        r[key]=''
                    continue
                r[key]=cat
                if case=='complete':
                    continue
                if case=='only_one' and i!=cart.SKU or i==EXTRA and case not in ('missing_active','blank_active'):
                    r.pop(key)
                if i==cart.SKU and case=='missing_active':
                    r.pop(key,None)
                if i==cart.SKU and case=='blank_active' or i==EXTRA and case=='blank_other':
                    r[key]=''
                if case=='one_word':
                    r['title']='River' if i==cart.SKU else 'Stone'
                if case=='missing_price' and i==cart.SKU:
                    r.pop('price',None)
                if case=='two_lines' and i==EXTRA:
                    r[key]='plates'
                if case=='two_lines' and i==cart.ALT:
                    r.pop(key,None)
            if case=='two_lines':
                q.items.append(a.Item('plate','plates',1,[]))
                q.cart_lines[EXTRA]=1
            if case=='changed_terms':
                q.order_limit=3
            if case in ('no_room','other_goal','missing_active','blank_active','exclusive','missing_price'):
                label=None
            if case in ('title_is_label','label_on_other_store'):
                q.read_args['earlier']=(tool,{key:label})
                q.read_calls['earlier']=[q.rows[cart.SKU],q.rows[cart.ALT]]
                if a.source_digest==V3:
                    assert key in q.shelf_by_use(tool)[0], (key,case,q.category_key(),q.shelf_by_use(tool),q.records_in(q.read_calls['earlier']))
            cat=q.category_key()
            eligibility=[q.basket_ok(),q.item_ids(1),q.rows_of_item(1),q.hx_shelf_key()]
            action=cart.emitted(q,q.first_lines)
            want=dict(name=tool,args={key:label,'max_price':9}) if label else None
            if case=='shared':
                want['args']['mode']='browse'
            assert not q.calls and q.msg_used==0
            rows[key+'/'+case]=dict(category=cat,earlier=eligibility,wire=action,expected=want,walked=sorted(q.walked),
                                     match=action==want,requests=q.calls,messages=q.msg_used)
    return rows


def run(candidate=None):
    raw=subprocess.check_output(['git','show','af4380d505612bc171734d97b5985041b16712d3:forks/fork_4/agent.py'],cwd=HERE).decode()
    assert __debug__ and sha256(raw.encode()).hexdigest()==V3
    variants=['v3','candidate'] if candidate else ['v3','global','loose','H']
    root=Path('/tmp/oro-f4-v1')
    root.mkdir(exist_ok=True)
    records={}
    with tempfile.TemporaryDirectory(dir=root) as folder:
        for arm in variants:
            path=Path(folder)/(arm+'.py')
            path.write_text(raw if arm=='v3' else candidate.read_text() if candidate else apply(raw,arm))
            rows=exercise(cart.load(path))
            if arm=='v3':
                ref=rows
            records[arm]=dict(sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
                total=len(rows),passed=sum(r['match'] for r in rows.values()),
                gains=[k for k,r in rows.items() if r['match'] and not ref[k]['match']],
                losses=[k for k,r in rows.items() if not r['match'] and ref[k]['match']],
                altered_eligibility=[k for k,r in rows.items() if r['earlier']!=ref[k]['earlier']],
                changed=[dict(case=k,after=v) for k,v in rows.items() if ref[k]!=v])
    return dict(arms=records,v3=ref)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2))
