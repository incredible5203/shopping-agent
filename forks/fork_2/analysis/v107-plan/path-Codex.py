"""Reproduce the authorization gap and compare instrumented and untouched execution."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'experiment-Codex.py'))
read,sha,pack,G,H,D=[X[k]for k in ('read','sha','pack','G','H','D')]
def measure(q,arms):
    sets=X['decks'](True)
    out={}
    for arm in arms:
        p=q/f'arms/{arm}.py'
        assert sha(p.read_bytes())==read(q/'meta.json')[arm]['sha256']
        pair=H['load'](str(p))
        control=H['load'](str(p))
        cls=pair[0].Loom
        events=[]
        def snap(ep):
            names='cart_rule cart_pause cart_at fixed_at msg_used msg_limit pay_term delivery_turn delivery_term mandate resumed_at reply_failed condition_stop cancelled_order edit_hold checkout_blocked'.split()
            return json.loads(json.dumps({n:vars(ep)[n]for n in names if n in vars(ep)},default=str))
        def wrap(name,f):
            def call(ep,*args,**kwargs):
                row=dict(method=name,before=snap(ep),line=f.__code__.co_firstlineno,step=ep.step)
                events.append(row)
                r=f(ep,*args,**kwargs)
                row.update(after=snap(ep),to=ep.step)
                if name in ('purchase_hold','refusal_stands'):row['return']=r
                if name=='act':row['tool']=args[0]
                return r
            return call
        for method in ('note_reply','record_spending','purchase_hold','note_cart','act','refusal_stands'):
            setattr(cls,method,wrap(method,getattr(cls,method)))
        for n in ('extra','interrupt','limits'):
            for k,(m,c)in sorted(sets[n].items()):
                if '/0/kit/movement/shared/direct/detail'not in k:continue
                events.clear()
                t=H['visit'](m,pair,c)
                assert t==H['visit'](m,control,c)
                out.setdefault(n+'/'+k,dict(answers=c['answers'],target=c['target'],initial=c['initial'],arms={}))['arms'][arm]=dict(
                    trace=events.copy(),actions=[a['role']for a in t['actions']],result=t['result'],errors=sorted(G['errors'](c,t)),digest=sha(pack(t)))
    return out
def check(raw):
    d=json.loads(lzma.decompress(raw))
    source=D['unpack'](J/'extended-Codex.json.xz')
    seq=D['unpack'](J/'sequence-Codex.json.xz')
    assert seq['inputs']==source['inputs'] and seq['base']==source['base']
    source['delta']['chain']=seq['delta']['chain']
    lines=['visit\tvariant\tturn\tprior_cap\tafter_record_spending\tfinal_cap\tprotected\tpause\trule\tpaid\terrors']
    for key,r in d.items():
        n,k=key.split('/',1)
        assert r['answers']==source['inputs'][n][k]['answers']
        for arm,t in r['arms'].items():
            if arm in source['delta']:
                o=source['delta'][arm][n].get(k,source['base'][n][k])
                assert t['digest']==sha(pack(o))and t['result']==o['result']
            for e in t['trace']:
                if e['method']!='note_reply':continue
                a=e['after']
                turn=a['msg_used']
                recorded=[v['after'].get('pay_term')for v in t['trace']if v['method']=='record_spending'and v['before']['msg_used']==turn]
                lines.append('\t'.join(map(str,(key,arm,turn,e['before'].get('pay_term'),recorded,a.get('pay_term'),bool(a.get('fixed_at')),a.get('cart_pause'),a.get('cart_rule'),t['result']['paid'],t['errors']))))
    return dict(archive=sha(raw),cases=len(d),programs=sorted(d[next(iter(d))]['arms'])),'\n'.join(lines)+'\n'
if __name__=='__main__':
    dst=J/'path-Codex.json.xz'
    table=J/'path-Codex.tsv'
    if len(sys.argv)>1:
        dst.write_bytes(lzma.compress(pack(measure(Path(sys.argv[1]),sys.argv[2:])),preset=3))
        doc,lines=check(dst.read_bytes())
        dst.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
        table.write_text(lines)
    assert check(dst.read_bytes())==(read(dst.with_suffix('')),table.read_text())
