"""Log permissions and dispatched tools on the same visits with and without intervention."""
from pathlib import Path
import runpy,lzma,sys,json
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J.parent/'v106-plan/contrast-Codex.py'))
L=runpy.run_path(str(J/'ledger-Codex.py'))
G,D,H,sha,pack,read,C=[X[k]for k in ('G','D','H','sha','pack','read','C')]
def select():
    groups=G['decks']()
    out={}
    for group,tags in dict(adverse=('ambiguous','reported','question','release','permission','next-text','denied','not-delivered','cancel-and-restart'),staged=('cap-release','cap-restart','cap-seller','cap-question','cap-lost','cap-delivery','cap-pay','cap-print'),early=('cap-release','cap-restart'),recovery=('ambiguous','ordinary')).items():
        for tag in tags:
            for k,(m,c)in sorted(groups[group].items()):
                if tag!=c['script']and not(group=='recovery'and c['policy']==tag):continue
                label=group+'/'+tag+'/'+c['route']+'/'+c['mode']
                if group in ('early','staged')and c['policy']=='ordinary':label+='/priced'
                out.setdefault(label,(k,m,c))
    return out
def run(q):
    picks=select()
    cases={key:dict(key=k,case=c)for key,(k,m,c)in picks.items()}
    rows={}
    for arm in ('base110',sys.argv[2]):
        f=J.parent.parent/'agent_v110.py' if arm=='base110' else q/f'arms/{arm}.py'
        assert sha(f.read_bytes())==read(q/'meta.json')[arm]['sha256']
        pair=H['load'](str(f))
        control=H['load'](str(f))
        logs=L['trace'](pair)
        rec=rows[arm]={}
        for tag,(k,m,c)in picks.items():
            logs.clear()
            t=H['visit'](m,pair,c)
            assert t==H['visit'](m,control,c)
            rec[tag]=dict(log=logs.copy(),visit=t)
    return dict(cases=cases,rows=rows)
def audit(raw):
    d=json.loads(lzma.decompress(raw))
    result={}
    for key,v in d['cases'].items():
        c=v['case']
        out=result[key]={}
        for arm,g in d['rows'].items():
            events=g[key]['log']
            r=g[key]['visit']
            changes=[e for e in events if e['name']=='note_reply']
            assert len(changes)==len(c['answers'])
            out[arm]=dict(turns=[[e['after'].get(x)for x in ('msg_used','cart_rule','cart_pause','fixed_at','cart_at','pay_term','delivery_turn','mandate')]for e in changes],
                calls=[a['role']for a in r['actions']],paid=r['result']['paid'],
                holds=sorted(set(e['answer']for e in events if e['name']=='purchase_hold'and e.get('answer'))))
    return dict(archive=sha(raw),count=len(result),paths=result)
if __name__=='__main__':
    dst=J/'branches-Codex.json.xz'
    if len(sys.argv)>1:
        raw=lzma.compress(pack(run(Path(sys.argv[1]))),preset=3)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(audit(raw),sort_keys=True,indent=1)+'\n')
    assert read(dst.with_suffix(''))==audit(dst.read_bytes())
