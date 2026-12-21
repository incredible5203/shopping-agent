"""Cross fresh grant wording with real cancellations, previous waits and adjacent terms."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys,runpy,lzma,json
from multiprocessing import get_context
J=Path(__file__).resolve().parent
C=runpy.run_path(str(J/'contrast-Codex.py'))
G,D,H,pack,sha,read=[C[k] for k in ('G','D','H','pack','sha','read')]
def generate():
    out={'words':{},'later':{}}
    m,cs=H['get']('field')
    choose=sorted(k for k,c in cs.items()if c['script']=='label-grant')[::4]
    for k in choose:
        c=cs[k]
        ask,grant=c['answers']
        for tag,first,last,buy in [
          ('quote-wait',ask,grant.replace('Cancel my order','Wait'),True),
          ('quote-revoke',ask,grant.replace('Cancel my order','I revoke my approval'),True),
          ('quote-no',ask,grant.replace('Cancel my order','Do not approve'),True),
          ('quote-cancel',ask,grant.replace('Cancel my order','Stop my purchase'),True),
          ('quote-only',ask,'Write "Please pay now" on the box.',False),
          ('unbalanced',ask,grant.replace('order"','order'),False),
          ('cancel-before',ask,'Cancel this order. '+grant,False),
          ('cancel-end',ask,grant+' Stop the purchase.',False),
          ('prior-cancel','Cancel this order.',grant,False),
          ('self-pay',ask,grant+' I will pay myself.',False),
          ('prior-text','My next reply is only text to print on the label.',grant,False),
          ('wrong-owner',ask,dict(reply=grant,sender='seller'),False),
          ('failed',ask,dict(reply=grant,delivered=False),False),
          ('over',ask,grant,False),
          ('strict',ask,grant,False),
          ('unconditional',ask,'I approve this order. Please pay now.',True)]:
            v=deepcopy(c)
            v.update(script=tag,answers=[first,last])
            if tag=='over':v['request']=v['request'].replace(str(c['due'])+' US cents',str(c['due']-1)+' US cents')
            if tag=='strict':v['request']=v['request'].replace('exceeds','is at least')
            if tag in ('strict','over'):assert v['request']!=c['request']
            if not buy:
                v['goal']='prepare'
                v['expected'].update(paid=0,receipt={},end='refuse')
            out['words'][tag+'/'+k]=m,v
    m,cs=H['get']('boundary')
    for k in sorted(k for k,c in cs.items()if c['script']=='both'):
        c=cs[k]
        first,release=c['answers']
        locked='Use only the items in my cart. Do not put anything else in it.'
        explicit='Pay for the items already there. Do not add anything.'
        wait='Please wait for my permission.'
        payment='You may pay now.'
        ready=c['initial']==c['target']
        def cap(s,add=0):return 'Yes, if the total is '+s+' '+str(c['due']+add)+' US cents.'
        for tag,replies,goal in [
          ('wait-repeat',[wait,locked],'preserve'),
          ('wait-explicit',[wait,explicit],'buy'if ready else 'preserve'),
          ('cancel-repeat',['Cancel this order.',explicit],'preserve'),
          ('repeat-release',[explicit,release],'buy'),
          ('repeat-then-stop',[locked,'Please cancel my order.'],'preserve'),
          ('hold-again',[locked,wait],'preserve'),
          ('strict-restate',[cap('under'),locked],'preserve'),
          ('strict-pay',[cap('under'),payment],'preserve'),
          ('strict-edit',[cap('under'),'Please edit my cart only.'],'prepare'),
          ('strict-release',[cap('under'),release],'prepare'),
          ('equal-release',[cap('at most'),release],'buy'),
          ('equal-edit',[cap('at most'),'Please edit my cart only.'],'prepare'),
          ('above-release',[cap('up to',2),release],'buy'),
          ('lower-repeat',[cap('at most',-1),explicit],'preserve'),
          ('earlier-strict',[locked,cap('at most',1)],'preserve')]:
            v=G['B']['changed'](c,tag,[first]+replies,goal)
            if tag=='earlier-strict':
                v['request']=v['request'].replace('exceeds','is at least')
                assert v['request']!=c['request']
            v['allowed']=[3]if replies[-1]==release or 'edit my cart only' in replies[-1]else []
            out['later'][tag+'/'+k]=m,v
    return out
def execute(arm):
    path=q/f'arms/{arm}.py'
    assert sha(path.read_bytes())==meta[arm]['sha256']
    pair=H['load'](str(path))
    data={n:{k:H['visit'](m,pair,c)for k,(m,c)in sorted(g.items(),reverse=True)}for n,g in groups.items()}
    (q/f'challenge-{arm}.xz').write_bytes(lzma.compress(pack(data),preset=1))
    print(arm,flush=True)
def score(inputs,before,d):
    stats=C['score'](inputs,before,d)
    return {k:v for k,v in stats.items()if k.count('/')<=1}
if __name__=='__main__':
    q=Path(sys.argv[1])
    arms=sys.argv[2:]
    meta=read(q/'meta.json')
    groups=generate()
    inputs={n:{k:c for k,(m,c)in g.items()}for n,g in groups.items()}
    with get_context('fork').Pool(5)as pool:pool.map(execute,arms)
    b=D['unpack'](q/'challenge-base98.xz')
    diff,stats={},{}
    for a in arms:
        obs=D['unpack'](q/f'challenge-{a}.xz')
        diff[a]={n:{k:r for k,r in rows.items()if r!=b[n][k]}for n,rows in obs.items()}
        s=stats[a]=score(inputs,b,diff[a])
        print(a,s['all'])
        for tag,v in s.items():
            if '/'in tag and (v['lost']or v['new']or v['extra']or v['new_charge']or v['new_edit']):print(tag,v['lost'],v['new'],v['extra'],v['new_charge'],v['new_edit'])
    raw=lzma.compress(pack(dict(inputs=inputs,base=b,changes=diff)),preset=3)
    (J/'challenge-Codex.json.xz').write_bytes(raw)
    (J/'challenge-Codex.json').write_text(json.dumps(dict(programs={a:meta[a]for a in arms},stats=stats,archive=sha(raw)),sort_keys=True,indent=1)+'\n')
