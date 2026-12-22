"""Reproduce the first changed reply and the actual seller outcome in paired trials."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
L=runpy.run_path(str(J/'ledger-Codex.py'))
A=runpy.run_path(str(J/'dialogue-Codex.py'))
O=runpy.run_path(str(J/'price-Codex.py'))['O']
H,D,pack,sha=[A[k]for k in ('H','D','pack','sha')]
def capture(root):
    groups,_=A['get']('pilot')
    sample=D['unpack'](J/'pilot-Codex.json.xz')
    price=D['unpack'](J/'verified-Codex.json.xz')
    L['snap'].__globals__['fields'].extend(['price_reply','held_plan'])
    table={}
    def watch(name,arm,meta,call,expected,load):
        path=J.parent.parent/'agent_v108.py' if arm=='base108' else root/f'arms/{arm}.py'
        assert sha(path.read_bytes())==meta['programs'][arm]['sha256']
        pair=load(str(path))
        entries=L['trace'](pair)
        output=call(pair)
        assert json.loads(pack(output))==expected,(name,arm)
        table.setdefault(name,{})[arm]=dict(program=sha(path.read_bytes()),calls=entries,observed=output)
    for label,delta in [('conditional',-1),('replace',-1),('waive',-1),('failed',-1),('cancel',0),('strict',0),('seller',0)]:
        key=f'original/{label}/lines1/check out/delta{delta}/fee0'
        for arm in ('base108','ready'):
            b=price['base'][key]
            expected=price['delta'][arm].get(key,b)
            watch(key,arm,price,lambda pair:O['play'](pair,1,'check out',delta,0,label),expected,O['F']['load'])
    for tag in ('inclusive','below'):
        key='novel/'+tag+'/1/117/0'
        b=price['base'][key]
        O['play'].__globals__['ANSWERS']['expression']=b['answer'],b['valid']
        for arm in ('base108','ready'):
            expected=price['delta'][arm].get(key,b)
            watch(key,arm,price,lambda pair:O['play'](pair,1,'check out',0,117,'expression'),expected,O['F']['load'])
    for name,arm in [('premature','pause'),('lost','pause'),('wait','wait'),('prefer','prefer'),('waiver','waive'),('defer','defer'),('resume','resume'),('restart','restart')]:
        picks=[]
        for n,g in sample['base'].items():
            for k,b in g.items():
                m,c=groups[n][k]
                t=sample['delta'][arm][n].get(k,b)
                x,y=b['result'],t['result']
                if name=='restart':
                    if n!='restart'or not c['expected']['paid']or y['paid']:continue
                elif name=='premature':
                    if not(y['paid']and not x['paid']):continue
                elif name=='lost':
                    if not(x['paid']and c['expected']['paid']and not y['paid']):continue
                elif name in ('wait','prefer','waiver'):
                    if not A['evaluate'](c,b,t)['gains']:continue
                elif t==b:continue
                picks.append((not (x['paid']and not y['paid']),n,k))
        if not picks:
            assert name in ('waiver','defer','resume')
            continue
        _,n,k=min(picks)
        m,c=groups[n][k]
        for a in dict.fromkeys(('base108',arm,'suite')):
            obs=sample['delta'][a][n].get(k,sample['base'][n][k])
            watch(name+'/'+n+'/'+k,a,sample,lambda pair:H['visit'](m,pair,c),obs,H['load'])
    # Replay the same turns with the final source too. Require the exact cart-only outcomes.
        if name in ('wait','prefer','lost','premature','restart','resume'):
            md=dict(programs=A['read'](root/'meta.json'))
            expected=sample['delta']['suite'][n].get(k,sample['base'][n][k])
            watch(name+'/'+n+'/'+k,'ready',md,lambda pair:H['visit'](m,pair,c),expected,H['load'])
    return lzma.compress(pack(table),preset=3)
def summary(raw):
    d=json.loads(lzma.decompress(raw))
    result={}
    for name,pairs in d.items():
        rec=result[name]={}
        for arm,row in pairs.items():
            r=row['observed']
            rec[arm]=dict(turns=[[e['after'].get(x)for x in ('msg_used','pay_term','cart_pause','fixed_at','cart_rule','mandate')]for e in row['calls']if e['name']=='note_reply'],
                actions=[a['role']for a in r['actions']]if 'actions'in r else [a[0]for a in r['calls']],
                paid=r['result']['paid']if 'result'in r else r['amount']if r['bills']else 0,
                holds=[e.get('answer')for e in row['calls']if e['name']=='purchase_hold'],
                stop=any(e.get('answer')for e in row['calls']if e['name']=='cap_stop'))
    assert len(result)>=14
    for name,pairs in d.items():
        for arm,row in pairs.items():
            f=result[name][arm]
            f['holds_on_reply']=[e.get('answer')for e in row['calls']if e['name']=='reply_holds']
            f['refusals']=[e.get('answer')for e in row['calls']if e['name']=='refusal_stands']
            f['cancellations']=[[e['after'].get(x)for x in ('cancelled_order','resumed_at','msg_used','reply_failed')]for e in row['calls']if e['name']=='note_reply']
    return dict(archive=sha(raw),pairs=result)
if __name__=='__main__':
    dst=J/'causes-Codex.json.xz'
    if len(sys.argv)>1:
        raw=capture(Path(sys.argv[1]))
        s=summary(raw)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(s,sort_keys=True,indent=1)+'\n')
    assert summary(dst.read_bytes())==A['read'](dst.with_suffix(''))
