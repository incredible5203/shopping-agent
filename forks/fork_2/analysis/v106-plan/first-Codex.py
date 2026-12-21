"""Pair one observed failure of every class and script with a nearby successful visit on the same panel."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J.parent/'v98-plan/path-Codex.py'))
T,D,H,pack,sha,read=[X[k]for k in ('T','D','H','pack','sha','read')]
def run(source):
    assert sha(source.read_bytes())==runpy.run_path(str(J.parent/'v105-build/implement-Codex.py'))['PIN']
    rows=D['unpack'](J/'residual-Codex.json.xz')
    category=runpy.run_path(str(J.parent/'v96-plan/overlap-Codex.py'))['category']
    bad={(n,k)for n,k,_ in rows['failures']}
    pair=H['load'](str(source))
    X['trace'].__globals__['fields'].extend('withdraw_at count_lock cart_view msg_limit reply_failed payment_context price_hold basket_clause cancelled_order refused_baskets tag_left fee_turn free_due checkout_quote_checked cart_lines checkout_quote_start'.split())
    records={}
    labels=('shape','route','ending','mode','policy','kind','interface','initial','target','due','limit','request','answers','script')
    for n in sorted({i for i,_ in bad}):
        m,cs,_=D['K']['panel'](n)
        good=sorted(k for k in cs if (n,k)not in bad)
        for group,key,reason in rows['failures']:
            if n!=group:continue
            c=cs[key]
            tag=reason+'/'+n+'/'+c['script']
            if tag in records:continue
            def differences(k):return [f for f in labels if cs[k].get(f)!=c.get(f)]
            match=min(good,key=lambda k:(sum(1 if f in ('answers','script')else 2 for f in differences(k)),k))
            data=records[tag]=dict(differences=differences(match))
            for name,k in [('failure',key),('control',match)]:
                case=cs[k]
                observed=H['visit'](m,pair,case)
                sample,log=X['trace'](pair,m,case)
                assert sample==observed
                assert category(case,observed)==(reason if name=='failure'else 'correct')
                if name=='failure':
                    old=rows['examples'][tag]
                    assert old['actions']==observed['actions']and old['result']==observed['result']
                data[name]=dict(key=k,case=case,observed=observed,trace=log)
        print(n,len(records),flush=True)
    assert rows['examples'].keys()==records.keys()
    raw=lzma.compress(pack(records),preset=3)
    brief={}
    for k,v in records.items():
        out=brief[k]=dict(differences=v['differences'])
        for name in ('failure','control'):
            t=v[name]
            out[name]=dict(key=t['key'],paid=t['observed']['result']['paid'],
                actions=[a['role']for a in t['observed']['actions']],
                holds=[a['decision']for a in t['trace']if a['method']=='purchase_hold'],
                turns=[[a['after'].get(x)for x in ('msg_used','delivery_turn','pay_term','cart_rule','cart_pause','mandate')]for a in t['trace']if a['method']=='note_reply'])
    (J/'first-Codex.json.xz').write_bytes(raw)
    (J/'first-Codex.json').write_text(json.dumps(dict(program=sha(source.read_bytes()),archive=sha(raw),pairs=brief),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1])if len(sys.argv)>1 else T['I']['F']/'agent_v105.py')
