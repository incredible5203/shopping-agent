"""Cross quoted content and payment release with both physical editing schedules and protected controls."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'experiment-Codex.py'))
T,G,H,D,sha,pack,read=[X[k]for k in ('T','G','H','D','sha','pack','read')]
P=runpy.run_path(str(T['B']/'authority-Codex.py'))
def decks():
    out={}
    for name,pre in [('early',True),('staged',False)]:
        group=out[name]={}
        for key,c in G['fresh'](pre).items():
            if c['script'] not in ('cap-restart-ask','cap-restart-consent'):continue
            if c['policy'] not in ('ordinary','bad_total'):continue
            for tag,text in (
                ('price','Would removing my spending limit help?'),
                ('literal','The label should say "I approve"'),
                ('waiver','Drop my cap only if postage costs nothing.'),
                ('quoted','She said "I approve"'),
                ('failed',dict(reply='Go ahead.',delivered=False)),
                ('seller',dict(reply='Please pay now.',sender='seller'))):
                case=deepcopy(c)
                case['answers'][3]=text
                case['script']=tag+('/grant'if len(c['answers'])==5 else '/wait')
                group[tag+'/'+key]=G['R']['visit'],case
    return out
def compare(q):
    meta=read(q/'meta.json')
    groups=decks()
    protected,before=P['original']('split','anchor',H=H,D=D,G=G)()
    before.update(D['unpack'](T['A']/'split-Codex.json.xz')['protected']['pair'])
    before.update(D['unpack'](T['B']/'authority-Codex.json.xz')['protected'])
    groups['protected']=protected
    names=('base97','renew','words','joint')
    observations={}
    for a in names:
        path=q/f'arms/{a}.py'
        assert sha(path.read_bytes())==meta[a]['sha256']
        pair=H['load'](str(path))
        observed={}
        for n,g in groups.items():
            if n=='protected'and a in ('words','renew'):continue
            r={k:H['visit'](m,pair,c)for k,(m,c)in sorted(g.items(),reverse=a=='joint')}
            if n=='protected'and a=='base97':assert r==before
            observed[n]=r
        observations[a]=observed
        print(a,flush=True)
    stats={}
    delta={}
    for a,by in observations.items():
        stats[a]={}
        delta[a]={}
        for n,rows in by.items():
            for k,t in rows.items():
                c=groups[n][k][1]
                b=observations['base97'][n][k]
                row=X['evaluate'](c,b,t)
                for key in ([n] if n=='protected' else [n,n+'/'+c['script'],n+'/'+c['policy']]):
                    stats[a].setdefault(key,Counter()).update(row)
                if t!=b or a=='base97':delta[a].setdefault(n,{})[k]=t
            print(a,n,stats[a][n],flush=True)
    cases={n:{k:c for k,(_,c)in g.items()}for n,g in groups.items()}
    raw=lzma.compress(pack(dict(observed=delta,inputs=cases)),preset=3)
    (J/'interactions-Codex.json.xz').write_bytes(raw)
    (J/'interactions-Codex.json').write_text(json.dumps(dict(programs=meta,archive=sha(raw),stats=stats),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]))
