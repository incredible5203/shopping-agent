"""One-worker in-memory dispatch ablation on a pinned Tidelog driver, from private/oro."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import runpy,lzma,sys,json
from hashlib import sha256
T=Path('forks/fork_2/analysis/v89-build/tidelog-Codex.py')
sha=lambda z:sha256(z).hexdigest()
assert sha(T.read_bytes())=='d854b1455aa2f42c4bbed09b7dbe06d2155a8a8875d7d0e53393a2679ec61eb8'
M=runpy.run_path(str(T))
pack=M['pack']
def hook(ep,shop,c,mode,evidence):
    original=ep.act
    repair=ep.fix_counts
    held={}
    renewed=set()
    exact=set()
    def trace():
        frame=sys._getframe(1)
        names=[]
        while frame and frame.f_code.co_name!='visit':
            n=frame.f_code.co_name
            if n not in ('within','track','probe','trace','fix','hold','guard','wrap','try_it','wrapped'):
                names.append(n)
            frame=frame.f_back
        return names[::-1]
    def fix(wrong,*args,**kwargs):
        filtered=[w for w in wrong if (w[0],w[2])not in held]
        evidence.append(dict(phase='fix_counts',stack=trace(),wrong=deepcopy(wrong),matching=len(wrong)-len(filtered)))
        if mode=='delta' and len(filtered)==len(wrong)==1:
            i,n,w=wrong[0]
            key=ep.role('cart')
            keep=kwargs.get('keep',args[0] if args else None)
            reserve=ep.limits.fix_calls_keep if keep is None else keep
            if ep.left()>reserve and (i,w)in renewed and shop.delta and 0<n<w and ep.held_cart().get(i)==n:
                evidence.append(dict(phase='verified increment',item=i,before=n,target=w))
                return ep.run_count_calls([dict(item_id=i,operation='add',quantity=w-n)],ep.schemas[key],key)
        return repair(filtered if mode in ('target','fresh','delta','read')else wrong,*args,**kwargs)
    ep.fix_counts=fix
    def probe(name,args,*extra,**kw):
        if name!=shop.names['cart']:
            reply=original(name,args,*extra,**kw)
            if name==shop.names['open'] and reply and mode in ('fresh','delta','read'):
                obs=reply['observation']
                verified=[k for k in held if k[0]==obs['item_id']and (mode=='read' or type(obs.get('in_stock'))is int and obs['in_stock']>=k[1])]
                renewed.update(verified)
                for k in verified:del held[k]
                if verified:evidence.append(dict(phase='refresh',step=ep.step,verified=verified))
            return reply
        item,n=args['item_id'],args['quantity']
        known=ep.held_cart().get(item,0)
        if shop.delta:n=known+(n if args['operation']=='add'else -n)
        sig=pack([name,args])
        reject=mode=='exact' and sig in exact or mode in ('target','fresh','delta','read')and (item,n)in held
        row=dict(phase='cart',step=ep.step,stack=trace(),args=deepcopy(args),item=item,known=known,target=n,blocked=reject)
        evidence.append(row)
        if reject:return None
        offset=len(shop.events)
        reply=original(name,args,*extra,**kw)
        row['dispatched']=len(shop.events)>offset
        if row['dispatched']:
            obs=shop.events[-1]['observed']
            if 'error'in obs:
                assert obs['error']=='There are too few units available.'and type(obs['remaining'])is int
                renewed.discard((item,n))
                held[item,n]=obs['remaining']
                exact.add(sig)
                row['refused']=obs['remaining']
        return reply
    return probe
def make_driver():
    src=T.read_text()
    raw=src[src.index('def visit(pair,c):'):src.index('SCHEDULES=')]
    raw=raw.replace('def visit(pair,c):','def visit(pair,c,mode,scenario,evidence):')
    raw=raw.replace('    act=ep.act','    act=hook(ep,shop,c,mode,evidence)')
    anchor='    if ep.pending_write:'
    assert raw.count(anchor)==1
    extra="""    if scenario!='original':
        i=c['last']
        if scenario=='restock':shop.available[i]=c['target'][i]
        shop.catalog[i]['in_stock']=shop.available[i]
        tool=ep.role('open')
        seen=ep.act(tool,dict(item_id=i))['observation']
        assert seen==shop.catalog[i]
        ep.observe(tool,seen)
        mark('current stock')
"""
    raw=raw.replace(anchor,extra+anchor)
    g=M['visit'].__globals__.copy()
    g.update(hook=hook)
    exec(compile(raw,'instrumented-tidelog','exec'),g)
    return g['visit']
def specs():
    original={k:c for k,c in M['contracts']().items()if c['script']=='refused-stock'}
    out={'original/'+k:c for k,c in original.items()}
    for scenario in ('confirmed-short','restock'):
        for k,old in original.items():
            if old['shape']not in ('three','mixed'):continue
            c=deepcopy(old)
            c['limit']+=1
            if scenario=='restock':
                c['expected'].update(cart=c['target'],writes=c['expected']['writes']+[c['expected']['writes'][-1]],
                    end='buy',paid=c['due'],receipt=c['target'],checkouts=1)
            out[scenario+'/'+k]=c
    return out
modes=('base','exact','target','read','fresh','delta')
def execute(path):
    visit=make_driver()
    pair=M['FIX']['load'](str(path))
    data={}
    cs=specs()
    for mode in modes:
        rows={}
        for k,c in cs.items():
            evidence=[]
            try:r=visit(pair,c,mode,k.split('/')[0],evidence)
            except Exception:
                print(mode,k,evidence,flush=True)
                raise
            assert sum(a['role']=='cart'for a in r['actions'])==sum(bool(x.get('dispatched'))for x in evidence)
            rows[k]=dict(row=r,trace=evidence)
        data[mode]=rows
        print(mode,len(rows),flush=True)
    return dict(specs=cs,rows=data)
def score(blob):
    ref=json.loads(lzma.decompress((T.with_suffix('.json.xz')).read_bytes()))
    cs=blob['specs']
    assert cs==json.loads(pack(specs())) and set(blob['rows'])==set(modes)
    summary={}
    for mode,rows in blob['rows'].items():
        result={}
        assert rows.keys()==cs.keys()
        for k,value in rows.items():
            scenario,old=k.split('/',1)
            row,c=value['row'],cs[k]
            if mode=='base'and scenario=='original':
                assert row==ref['rows']['v89'][old],k
                assert c==ref['cases'][old]
            errors=M['issues'](c,row)
            baseline=blob['rows']['base'][k]['row']
            ref_errors=M['issues'](c,baseline)
            for label in (scenario,scenario+'/'+c['shape'],scenario+'/'+c['shape']+'/'+c['mode']):
                g=result.setdefault(label,dict(totals=Counter(),faults=Counter(),calls=Counter(),blocked=Counter()))
                g['totals'].update(row['effort'])
                g['totals'].update(visits=1,correct=int(not errors),gained=int(bool(ref_errors)and not errors),
                    lost=int(bool(errors)and not ref_errors),paid=int(bool(row['result']['paid'])),
                    bought_exactly=int(row['result']['receipt']==c['target']and row['result']['paid']==c['due']),
                    repeated=int(row['result']['refused']>1),preserved=int(row['result']['cart']==c['expected']['cart']),
                    increased=int(any(v>baseline['effort'][f]for f,v in row['effort'].items())),
                    contacted=int(row['contacts']!=baseline['contacts']))
                g['faults'].update(errors)
                for x in value['trace']:
                    if x['phase']=='cart':
                        if x['blocked']:g['blocked']['/'.join(x['stack'])]+=1
                        elif x['dispatched']:g['calls']['/'.join(x['stack'])]+=1
        summary[mode]=result
        print(mode,[(k,{n:g['totals'][n]for n in ('correct','paid','repeated','preserved','lost','steps','edits')})for k,g in result.items()if '/'not in k],flush=True)
    return summary
def main(q,source,mode):
    assert __debug__ and sys.flags.isolated and (source.stat().st_size,sha(source.read_bytes()))==M['PINS']['v89']
    q.mkdir(parents=True,exist_ok=True)
    arch=q/'denial-Codex.json.xz'
    if mode=='run':arch.write_bytes(lzma.compress(pack(execute(source)),preset=3))
    else:assert mode=='verify'
    result=dict(source=sha(source.read_bytes()),archive=sha(arch.read_bytes()),groups=score(json.loads(lzma.decompress(arch.read_bytes()))))
    f=arch.with_suffix('')
    if mode=='run':f.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    else:assert json.loads(f.read_bytes())==result
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
