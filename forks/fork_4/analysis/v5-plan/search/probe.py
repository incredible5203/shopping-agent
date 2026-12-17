"""Cheaper-query selection under incomplete field coverage. No inference or remote I/O."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE.parents[1]/'v4-plan/search/probe.py'))
c=OLD['cart']
EXTRA=OLD['EXTRA']
PIN='be67e48d5ebd6a37720133b72833c694686e512b'
BASE='07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f'
ROOT=Path('/tmp/oro-f4-v1/v5-discovery')
ARMS=('v4','schema','observed','strict')
MARK='        lines = self.priced_lines(cat_key, cart)\n'
OBS="""        if cat_key in ('title','brand','name') and shelf in ('department','category','shelf','aisle'):
            for idx,(i,price,label) in enumerate(lines):
                value=self.rows[i].get(shelf)
                if not isinstance(value,str) or not value.strip():
                    continue
                if any(t==tool and args.get(shelf)==value and any(k==i and r.get(shelf)==value for k,r in self.records_in(self.read_calls.get(m))) for m,(t,args) in self.read_args.items()):
                    lines[idx]=(i,price,value)
"""
STRICT=OBS[:OBS.index('                if any(')]+"""                shown=False
                for m,(t,args) in self.read_args.items():
                    if t!=tool or shelf not in args or (self.read_at.get(m) or (-1,))[0]!=self.version:
                        continue
                    rows=self.records_in(self.read_calls.get(m))
                    if not any(k==i for k,r in rows):
                        continue
                    if args.get(shelf)!=value or any(r.get(shelf)!=value for k,r in rows):
                        break
                    if args=={**base,shelf:value} and len({k for k,r in rows})>=2 and all(r==self.rows.get(k) for k,r in rows):
                        shown=True
                else:
                    if shown:
                        lines[idx]=(i,price,value)
"""


def make(src,name):
    assert src.count(MARK)==1
    if name=='schema':
        return OLD['apply'](src)
    return src.replace(MARK,MARK+dict(v4='',observed=OBS,strict=STRICT)[name])


# The shop contract supplied to this test maps one capped label to the eligible
# item. The last two controls have identical visible unsliced history with
# different behavior only once a cap is supplied.
CASES={
    'aligned':'mugs','other_store':'Mug','not_active':'Mug','absent_active':'Mug',
    'unsupported':'Mug','empty':'Mug','stale_version':'Mug','changed_row':'Mug',
    'mixed_sellers':'Mug','conflicting_title':'Mug','next_page_only':'Mug',
    'cross_filter':'Mug','only_active':'mugs','cart_mode':'Mug',
    'prior_different_pages':'Mug','prior_returns_title':'Mug',
    'no_room':None,'other_goal':None,'shared_browse':'mugs',
    'literal_under_cap':'Mug',
}


def setup(a,key,case):
    q,_=c.seeded(a)
    q.max_steps=64
    q.env.step=63 if case=='no_room' else 1
    q.brief['pick']='most' if case=='other_goal' else 'cheapest'
    q.roles['search']='Look'
    schema=c.check.tool('Look',**{key:'string','max_price':'integer','page':'integer','seller':'string'})['function']['parameters']
    schema['required']=[key]
    args={key:'mugs'}
    if case in ('shared_browse','cart_mode'):
        q.roles['cart']='Look'
        schema['properties']['mode']=dict(type='string',enum=['browse','add'])
        schema['required']=['mode']
        args['mode']='add' if case=='cart_mode' else 'browse'
    q.schemas={'Look':schema}
    for i,r in q.rows.items():
        label=r.pop('category')
        if i!=EXTRA and not (i==c.SKU and case=='absent_active'):
            r[key]=label
    q.page_args['Look']='page'
    held=dict(q.rows[c.SKU])
    alt=dict(q.rows[c.ALT])
    def put(tool,fields,rows,delta=0):
        m=q.call_mark(tool,fields)
        q.read_calls[m]=rows
        q.read_args[m]=(tool,fields)
        q.read_at[m]=(q.version+delta,1)
    if case=='prior_returns_title':
        args[key]='Mug'
    if case=='cross_filter':
        args['seller']='Kiosk'
    if case=='next_page_only':
        args['page']=3
    if case=='changed_row':
        held['title']='Former'
    if case=='mixed_sellers':
        alt[key]='other'
    if case!='unsupported':
        rows={'empty':[],'only_active':[held],'not_active':[alt]}.get(case,[held,alt])
        put('Different' if case=='other_store' else 'Look',args,rows,-1 if case=='stale_version' else 0)
    if case=='conflicting_title':
        put('Look',{key:'Mug'},[held,alt])
    if case=='prior_different_pages':
        put('Look',{key:'mugs','page':2},[held,dict(alt,**{key:'plates'})])
    return q


def state(q):
    return [q.category_key(),q.basket_ok(),q.item_ids(1),q.rows_of_item(1),q.hx_shelf_key()]


def decisions(a):
    rows={}
    for key in ('category','department','shelf','aisle'):
        for case,label in CASES.items():
            q=setup(a,key,case)
            before=state(q)
            action=c.emitted(q,q.first_lines)
            want=dict(name='Look',args={key:label,'max_price':9}) if label else None
            if case in ('shared_browse','cart_mode'):
                want['args']['mode']='browse'
            assert not q.calls and q.msg_used==0 and not q.cost
            rows[key+'/'+case]=dict(earlier=before,walked=sorted(q.walked),wire=action,expected=want,match=action==want)
    return rows


def follow(a):
    # Return a cheaper SKU only if the capped request fits.
    # This fixture has no detail or purchase tool calls on the tested path.
    out={}
    for case in ('aligned','literal_under_cap'):
        q=setup(a,'category',case)
        before=state(q)
        wire=[]
        new='D-5071'
        def respond(path,body):
            assert path=='/environment/call' and body['action']['name']=='Look'
            wire.append(body['action'])
            label=body['action']['args']['category']
            rows=[dict(q.rows[c.ALT]),dict(q.rows[c.SKU])]
            if label==CASES[case]:
                rows.append(dict(q.rows[c.SKU],sku=new,title='Stone' if case=='aligned' else 'Mug',price=5))
            return SimpleNamespace(error=None,data=dict(step=body['step'],observation=rows,finished=False))
        c.check.OfflineProxy.case=SimpleNamespace(respond=respond)
        q.first_lines()
        assert not q.calls and not q.msg_used and not q.cost and not any('crash' in t['kind'] for t in q.trace)
        after=state(q)
        seen=sorted(q.walked)
        q.first_lines()
        out[case]=dict(before=before,after=after,seen=seen,wire=wire,walked=sorted(q.walked),
            found=new in q.rows,owned=new in q.item_ids(1),claimed=new in q.claim_rows,
            in_pool=new in q.cheaper_pool(q.cart_ids(),q.category_key(),q.row_kind(c.SKU,q.category_key()),9),
            covered=q.below_read(c.SKU),messages=q.msg_used,requests=q.calls,cost=q.cost)
    return out


def summary(rows,base):
    return dict(cases=len(rows),passed=sum(r['match'] for r in rows.values()),
        gains=[k for k,r in rows.items() if r['match'] and not base[k]['match']],
        losses=[k for k,r in rows.items() if not r['match'] and base[k]['match']],
        changed_ownership=[k for k,r in rows.items() if r['earlier']!=base[k]['earlier']],
        changed_prior_successes=[k for k,r in rows.items() if base[k]['match'] and r!=base[k]],
        digest=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())


def main():
    raw=subprocess.check_output(['git','show',PIN+':forks/fork_4/agent.py'],cwd=HERE)
    assert __debug__ and sha256(raw).hexdigest()==BASE
    ROOT.mkdir(exist_ok=True,parents=True)
    table={}
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        for name in ARMS:
            dest=Path(folder)/(name+'.py')
            dest.write_text(make(raw.decode(),name))
            a=c.load(dest)
            prior=OLD['exercise'](a)
            added=decisions(a)
            if name=='v4':
                ref,more=prior,added
                assert ref==json.loads((HERE.parents[1]/'v4-plan/search/results.json').read_bytes())['v3']
            table[name]=dict(bytes=dest.stat().st_size,sha256=a.source_digest,prior=summary(prior,ref),
                added=summary(added,more),follow=follow(a),
                wire={k:r['wire'] for k,r in added.items() if k.startswith('category/')})
    for name,old,extra in [('v4',(44,0,0),(68,0,0)),('schema',(72,36,8),(20,12,60)),
                           ('observed',(44,0,0),(44,12,36)),('strict',(44,0,0),(72,8,4))]:
        for group,expected in [('prior',old),('added',extra)]:
            s=table[name][group]
            assert s['cases']==80 and not s['changed_ownership']
            assert (s['passed'],len(s['gains']),len(s['losses']))==expected
        for r in table[name]['follow'].values():
            assert len(r['wire'])==1 and not r['covered']
    ref=table['v4']['follow']
    strict=table['strict']['follow']
    assert ref['literal_under_cap']['in_pool'] and not strict['literal_under_cap']['found']
    assert strict['aligned']['claimed'] and not strict['aligned']['in_pool']
    return dict(commit=PIN,expected=CASES,arms=table)


if __name__=='__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
