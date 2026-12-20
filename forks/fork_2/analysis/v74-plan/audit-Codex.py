"""Recompute paired order-level findings. The trials never write into an agent directory."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,sys
D=Path(__file__).parent
J=Path(sys.argv[1])
W=J/'review'
F=D.parent.parent
read=lambda p: json.loads(p.read_bytes())
get=lambda n: read(J/(n+'.json'))
sha=lambda p: sha256(p.read_bytes()).hexdigest()
bad=lambda x:bool(x['final'] and x['final']['decision']=='order'and not x['grade'])
def run():
    base=get('v73')
    assert len(base)==138 and base==get('v48')
    assert sha(F/'agent.py')==sha(F/'agent_v73.py')==sha(F/'dist/agent.py')=='c3150ebca8588443457e72722fc274bad439e63d55eca21d4dbae17870157954'
    trials={}
    for path in ('sources','check/sources','guard/sources','safe/sources'):
        trials.update(get(path)['trials'])
    for n,meta in trials.items():
        raw=J/'arms'/(n+'.py')
        assert sha(raw)==meta['sha256'] and raw.stat().st_size==meta['bytes']
    at=lambda r:r['scenario']+'/'+r['stub']
    keys={at(r):r for r in base}
    cases={r['id']:r for r in read(W/'problem_pack/scenarios.json')['scenarios']}
    assert len(cases)==23
    outputs=dict(pack=keys)
    summary={}
    def compare(rows,prev):
        assert rows.keys()==prev.keys()
        def delta(f):
            return [n for n in sorted(rows) if f(prev[n],rows[n])]
        out=dict(cases=len(rows),passed=sum(r['grade']for r in rows.values()),wrong=sum(bad(r)for r in rows.values()),
                 gains=delta(lambda b,r:r['grade']>b['grade']),losses=delta(lambda b,r:r['grade']<b['grade']),
                 added_wrong=delta(lambda b,r:bad(r)and r['final']!=b['final']),
                 stopped_wrong=delta(lambda b,r:bad(b) and not bad(r)),changed=delta(lambda b,r:b!=r))
        fields=('cost','steps','errors','model_calls','messages')
        out['resource_increases']={k:sum(r[k]>prev[n][k]for n,r in rows.items())for k in fields}
        out['max']={k:max(r[k]for r in rows.values())for k in fields}
        return out
    def panel(n,rows,prev):
        result=compare(rows,prev)
        summary[n]=result
        outputs[n]={k:rows[k]for k in result['changed']}
        return result
    for a in ('v73 p q m r a t pq qm pqm pqmr pqmra pqmrat pr pqr pqra h u g uh uhg up uph uphg hg x ux uxg ug xg uxgp z uz k uk').split():
        rows={at(r):r for r in get(a)}
        result=panel('pack/'+a,rows,keys)
        result['by_stub']={s:sum(r['grade'] for r in rows.values()if r['stub']==s)for s in sorted({r['stub']for r in base})}
        if a=='k':
            for n,r in rows.items():
                s=cases[r['scenario']]
                assert r['final'] and r['steps']<=s['max_steps']and r['messages']<=s['message_budget']
                assert r['cost']<5/90-.0067 and r['errors']==keys[n]['errors']
    for k,data in get('claude').items():
        rows={at(r):r for r in data}
        result=panel('handoff/'+k,rows,{n:keys[n]for n in rows})
        result['good']=sum(r['grade']for r in data if r['stub']=='good')
    for prefix,names,count in [('fresh','u x ux z uz k',46),('conflict','u x ux z uz k',20),
                               ('duties','u z uz d k uk',8),('permission','u d k uk',50),('new','k',24)]:
        prev=get(prefix+'-v73')
        assert len(prev)==count
        outputs[prefix]=prev
        for a in names.split():
            panel(prefix+'/'+a,get(prefix+'-'+a),prev)
    costs={}
    for test,n in [('pack',2),('permission',12),('new',8),('duties',0),('fresh',0),('conflict',0)]:
        s=summary[test+'/k']
        assert len(s['changed'])==n and s['changed']==s['stopped_wrong']
        assert not s['losses'] and not s['added_wrong'] and not s['gains']
        for key in s['changed']:
            o=outputs[test][key]
            r=outputs[test+'/k'][key]
            actions='acts'if test=='pack'else 'actions'
            assert o[actions][:-1]==r[actions][:-1]and r['final']['decision']=='decline'
            assert all(o[k]==r[k]for k in ('steps','messages','errors','events'))
            assert not r.get('approval')and not o.get('approval')and r['cost']<5/90-.0067
            costs[test+'/'+key]=[o['model_calls'],r['model_calls'],o['cost'],r['cost']]
    assert len(summary['conflict/ux']['added_wrong'])==5 and len(summary['duties/uz']['added_wrong'])==4
    assert len(summary['permission/d']['losses'])==8
    probes=get('probes')
    ordinary=probes['v73']['results']
    assert len(ordinary)==1536
    notes={}
    for a,v in probes.items():
        changed=[n for n,r in v['results'].items()if ordinary[n]!=r]
        notes[a]=dict(accepted=Counter(n.split('/')[-1]for n,r in v['results'].items()if r),
                      changed=Counter(n.split('/')[-1]for n in changed),**{k:r for k,r in v.items()if k!='results'})
    assert notes['uz']['changed']=={'valid':48,'renamed':48}
    outputs['probes']=probes
    tally={}
    for area,file in [('reference','snapshot'),('fork2','snapshot'),('fork4','snapshot'),('fork5','snapshot'),('fork5','earlier')]:
        src=read(W/'iso'/area/'work'/('results_'+file+'.json'))
        group=[x for x in src if x['stub']=='good']
        assert len(group)==len(set(x['scenario']for x in group))==23
        tally[area+'/'+file]=sum(x['grade']in (1,'PASS')for x in group)
    assert list(tally.values())==[18,4,16,0,0]
    out=J/'outcomes-Codex.json.xz'
    out.write_bytes(lzma.compress(json.dumps(outputs,sort_keys=True,separators=(',',':')).encode(),preset=3))
    return dict(control=sha(F/'agent.py'),prior=sha(F/'agent_v48.py'),handoff_counts=tally,layout=get('safe/layout'),
                alternatives=trials,probes=notes,panels=summary,blocked_call_costs=costs,
                outcomes_sha256=sha(out),decision='k only for offline build',release=False)
if __name__=='__main__':
    if not __debug__:raise SystemExit('require assertions')
    print(json.dumps(run(),sort_keys=True,indent=1))
