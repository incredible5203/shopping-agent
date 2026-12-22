"""Reproduce the first changed reply and the actual seller outcome in paired trials."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
L=runpy.run_path(str(J/'ledger-Codex.py'))
A=runpy.run_path(str(J/'dialogue-Codex.py'))
O=runpy.run_path(str(J/'price-Codex.py'))['O']
H,D,pack,sha=[A[k]for k in ('H','D','pack','sha')]
def capture(root):
    groups,_=A['get']('sample')
    sample,settle=[D['unpack'](J/(t+'-Codex.json.xz'))for t in ('sample','settle')]
    price=D['unpack'](J/'price-Codex.json.xz')
    table={}
    def watch(name,arm,meta,call,expected,load):
        path=J.parent.parent/'agent_v107.py' if arm=='base107' else root/f'arms/{arm}.py'
        assert sha(path.read_bytes())==meta['programs'][arm]['sha256']
        pair=load(str(path))
        entries=L['trace'](pair)
        output=call(pair)
        assert json.loads(pack(output))==expected,(name,arm)
        table.setdefault(name,{})[arm]=dict(program=sha(path.read_bytes()),calls=entries,observed=output)
    for label,delta in [('conditional',-1),('conditional',0),('replace',-1),('approve',-1),('veto',0)]:
        key=f'{label}/lines1/check out/delta{delta}/fee0'
        for arm in ('base107','wide','stop','both'):
            md=price if arm=='wide'else settle
            old=md['base']['original'][key]
            expected=md['delta'][arm]['original'].get(key,old)
            watch(key,arm,md,lambda pair:O['play'](pair,1,'check out',delta,0,label),expected,O['F']['load'])
    for name,tag,arm in [('premature','unauthorized payment','pause'),('preference','changed','preference'),('waiver','waiver','waiver'),('loss','lost','pause')]:
        for n,g in sample['delta'][arm].items():
            for k,t in g.items():
                m,c=groups[n][k]
                b=sample['base'][n][k]
                if name=='premature':
                    if tag not in A['G']['errors'](c,t)or 'over/'not in k:continue
                elif name=='loss':
                    if not(b['result']['paid']and c['expected']['paid']and not t['result']['paid']):continue
                elif tag not in k or not A['evaluate'](c,b,t)['gains']:continue
                for a,obs in [('base107',b),(arm,t)]:
                    watch(name+'/'+n+'/'+k,a,sample,lambda pair:H['visit'](m,pair,c),obs,H['load'])
                break
            else:continue
            break
        else:raise AssertionError(name)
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
    assert len(result)==9
    return dict(archive=sha(raw),pairs=result)
if __name__=='__main__':
    dst=J/'causes-Codex.json.xz'
    if len(sys.argv)>1:
        raw=capture(Path(sys.argv[1]))
        s=summary(raw)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(s,sort_keys=True,indent=1)+'\n')
    assert summary(dst.read_bytes())==A['read'](dst.with_suffix(''))
