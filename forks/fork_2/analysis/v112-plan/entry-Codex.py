"""Trace pre-dispatch state and real receipts under model omissions, schema changes and reordered visits."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,lzma,hashlib
K=Path(__file__).resolve().parent
N=K.parent/'v111-plan/race61'
q=Path(sys.argv[1])
out=Path(sys.argv[2])
old=json.loads((N/'entry-Codex.json').read_bytes())
src=N/'entry-Codex.py'
env=dict(__file__=str(src))
exec(compile(src.read_text().split('deck={')[0],str(src),'exec'),env)
load,play=env['S']['F']['load'],env['play']
fresh=[
 ('carafe','volume','at most 0.75 L','750 ml','751 ml'),
 ('cable','length','over 0.01 m','11 mm','1 cm'),
 ('tile','width','under 50 cm','499 mm','0.5 m'),
 ('pipe','length','at least 2 meters','200 cm','199.9 cm'),
 ('flask','volume','over 250 ml','0.251 liter','0.25 liters'),
 ('spool','width','at least 10 mm','1 cm','9.9999 mm'),
 ('pan','depth','at most 0.04 m','4 cm','4.1 cm'),
 ('tray','finish','ivory','ivory','gray')]
groups={}
for g,cases,shapes,steps in [('main',old['cases'],[0,1],[10,22]),('adverse',old['tests'],[0],[18]),('fresh',fresh,[0,1],[10,21])]:
    groups[g]={'/'.join(map(str,[case[0],omit,good]+([] if g=='adverse' else [alt,b]))):(case,omit,good,alt,b)
               for case,omit,good,alt,b in product(cases,[0,1],[0,1],shapes,steps)}
def run(a,reverse=False):
    path=q/f'arms/{a}.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==env['meta'][a]['sha256']
    pair=load(str(path))
    m=pair[0]
    act=m.Loom.act
    def track(s,name,args,preview=False):
        before=(s.step,s.rows_rev,s.cart_at)
        if name in (s.role('cart'),s.role('buy')):
            row=dict(before=before,tool=name,args=args,active=s.needs_now(),details=list(s.full.values()),term=s.pay_term,
                     pending=bool(s.pending_write),touched=s.cart_touched,process=len(s.process),questions=s.msg_used)
            log.append(row)
        else:row=None
        v=act(s,name,args,preview)
        if row is not None:row.update(step=s.step,edit_hold=s.edit_hold,checkout_blocked=s.checkout_blocked)
        return v
    m.Loom.act=track
    deck=[(g,k,v)for g,by in groups.items()for k,v in by.items()]
    if reverse:deck=sorted(deck,key=lambda r:(r[1].split('/')[1:],r[0],r[1]),reverse=True)
    rows={g:{}for g in groups}
    for group,k,v in deck:
        log=[]
        r=play(pair,*v)
        if a=='base'and group!='fresh':
            assert old['rows'if group=='main'else'adverse']['joint'][k]==r
        rows[group][k]=dict(outcome=r,trace=log)
    return rows
allrows={};report={}
for a in ('base','compact','parse','scale','metric','cache','edit','paired','together','fresh','selected','block'):
    data=allrows[a]=run(a)
    if a in ('base','paired','together','selected'):assert data==run(a,True)
    result=report[a]={}
    for g,by in data.items():
        stats=Counter()
        for k,r in by.items():
            b=allrows['base'][g][k]['outcome']
            x=r['outcome']
            stats.update(n=1,correct=x['correct'],edit=x['wrong_edit'],wrong=x['paid']and not x['valid'],miss=x['valid']and not x['paid'],
                         lost=b['correct']and not x['correct'],gained=x['correct']and not b['correct'],added_edit=x['wrong_edit']and not b['wrong_edit'],
                         calls=len(x['calls']),models=len(x['models']),more_models=len(x['models'])>len(b['models']))
        result[g]=stats
    print(a,[(r['correct'],r['edit'],r['wrong'],r['miss'],r['lost'])for r in result.values()],flush=True)
assert allrows['compact']==allrows['base']==allrows['cache']==allrows['fresh'] and allrows['metric']==allrows['paired']==allrows['selected']
raw=lzma.compress(json.dumps(dict(programs=env['meta'],fresh=fresh,rows=allrows),sort_keys=True,separators=(',',':')).encode(),preset=3)
(out/'entry-Codex.json.xz').write_bytes(raw)
(out/'entry-Codex.json').write_text(json.dumps(dict(results=report,archive=hashlib.sha256(raw).hexdigest()),indent=1,sort_keys=True)+'\n')
