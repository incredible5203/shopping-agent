"""Enforce the complete historical panels and inspect all differences from frozen v85."""
from pathlib import Path
import runpy,sys,json
from itertools import product
J=Path(__file__).parent
D=J.parent/'v85-reassessment'
V=runpy.run_path(str(D/'panels-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
read=V['read']
def check(q):
    arm='attributed'
    assert (q/f'arms/{arm}.py').read_text()==T['build'](arm)
    groups=V['unpack'](D.parent/'v85-plan/outcomes-Codex.json.xz')
    ribbons=groups['ribbons']
    ref=ribbons['v84']|ribbons['priced']
    rows=read(q/f'ribbons-{arm}.json')
    assert set(rows)==set(ref)
    diff={k:rows[k]for k in ref if ref[k]!=rows[k]}
    assert set(diff)=={f'{p}/cancel/tie/{f}/0/{e}' for p,f,e in product(('plain','sister'),('unit','same','mixed'),('direct','finish'))}
    for k,r in diff.items():
        a,b=ref[k],r
        assert set(a['errors'])=={'unauthorized edit','cart'}and not b['errors']
        assert dict(a,public=b['public'],errors=[])==b
        x,y=a['public'],b['public']
        assert x['messages']==y['messages']and x['status']==y['status']=='declined'
        assert not any(y[n]for n in ('writes','cart','attempts','models','cost','paid','receipt'))
        assert y['steps']==len(y['calls'])==2 and x['steps']>2 and not x['paid']
    # Use the same complete comparison with exactly these twelve verified transitions authorized.
    # Preserve the frozen reference and its expected primary outcome.
    source=(D/'panels-Codex.py').read_text()
    guard='        assert rows==correct,'
    assert source.count(guard)==1
    source=source.replace(guard,"        if n=='ribbons':correct=correct|diff\n"+guard)
    g={'__name__':'reconcile','__file__':str(D/'panels-Codex.py'),'diff':diff}
    exec(compile(source,'panels','exec'),g)
    g['validate'](q,arm)
    panel=read(q/'panels.json')
    old=read(D/'audit-Codex.json')['panels']
    assert panel['groups']['ribbons']==dict(old['groups']['ribbons'],gains=96,selected=696)
    assert panel==dict(old,arm=arm,groups=dict(old['groups'],ribbons=panel['groups']['ribbons']))
    panel['groups']['ribbons']['different_from_priced']=len(diff)
    for name,row in panel['groups'].items():
        if 'selected'in row:
            row['v85']=old['groups'][name]['selected']
            row['gains_since_v85']=row['selected']-row['v85']
    (q/'panels-Codex.json').write_text(json.dumps(panel,sort_keys=True,indent=1)+'\n')
    (q/'ribbon-delta.json').write_text(json.dumps(diff,sort_keys=True))
if __name__=='__main__':check(Path(sys.argv[1]))
