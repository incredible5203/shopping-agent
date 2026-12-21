"""Keep the v73 history checks and compare later sign-off outcomes with the complete v94 outdoor history."""
from pathlib import Path
import runpy,inspect,sys,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(J/'implement-Codex.py'))
D=runpy.run_path(str(A/'v73-plan/dependencies-Codex.py'))
C=runpy.run_path(str(A/'v59-plan/outdoor-Codex.py'))
def continuity(root,arm):
    original=runpy.run_path
    def load(file,*args,**kwargs):
        module=original(file,*args,**kwargs)
        if str(file).endswith('v68-plan/earlier-Codex.py'):
            lib=module['E']['T']['H']
            verify=I['read'](J/'lantern-Codex.json')
            old=inspect.getsource(lib['main'])
            assert old.count('assert not changes')==1
            env=dict(lib,expected_lamps={k:t for k,(b,t)in verify.items()})
            def confirm(label,b,t,arm):
                diff={k:[b[k],v]for k,v in t.items()if v!=b[k]}
                assert t.keys()==b.keys()
                assert diff==(I['read'](J/'contacts-Codex.json')[str(label)]if arm=='proof95'else {})
                for k,(old,new) in diff.items():
                    assert not new['errors']and old['cart']==new['cart']and old['messages']==new['messages']
                    assert len(new['models'])<len(old['models'])and len(new['calls'])<=len(old['calls'])
                    assert not new['no_fit']and not old['bills']
                    assert bool(new['bills'])==(old['errors']==['miss'])==k.startswith('quoted/')
                    assert not new['bills']or new['valid']
                return b
            env.update(confirm=confirm)
            old=old.replace('assert items==expected,label','items=confirm(label,expected,items,arm)')
            exec(old.replace('assert not changes',"assert changes==(expected_lamps if arm=='proof95'else {})"),env)
            lib['main']=env['main']
        return module
    from types import SimpleNamespace
    env=dict(D,runpy=SimpleNamespace(run_path=load))
    exec(inspect.getsource(D['continuity']),env)
    return env['continuity'](root,arm)
def compare(root,ref,arm):
    assert arm=='proof95'and I['sha']((root/'arms/proof95.py').read_bytes())==I['PIN']
    assert I['sha']((ref/'arms/linked94.py').read_bytes())==I['BASE']
    original=C['run'](ref/'arms/linked94.py')if '--resume'not in sys.argv else I['read'](root/'outdoor-control.json')
    expected=I['read'](A/'v68-plan/previous-Codex.json')['outdoor']
    assert C['H'](original)==expected['digest']
    if '--resume'in sys.argv:
        prior=I['read'](root/'outdoor-detail.json')
        observed=original|prior['changes']
        assert C['H'](observed)==prior['digest']
    else:observed=C['run'](root/'arms/proof95.py',True)
    assert original.keys()==observed.keys()
    detail=C['compare'](observed,original)
    print(detail['by']['total'],file=sys.stderr,flush=True)
    flags=detail['flags']
    for items in flags.values():items.sort()
    (root/'outdoor-detail.json').write_text(json.dumps(detail,sort_keys=True,indent=1)+'\n')
    assert set(flags)=={'gain','models','false_reason'}
    assert len(flags['gain'])==16
    assert set(flags['models'])==set(flags['false_reason'])<set(flags['gain']) and len(flags['models'])==3
    for k in flags['models']:
        b,t=original[k],observed[k]
        assert b['errors']==['charge']and b['bills']and not t['errors']and not t['bills']
        assert len(t['models'])==len(b['models'])+1 and len(t['calls'])==len(b['calls'])
        assert t['reason'].startswith('Sorry, nothing in the store')
    (root/'outdoor-control.json').write_text(json.dumps(original,sort_keys=True))
    for k,t in detail['changes'].items():
        b=original[k]
        if k not in detail['flags']['gain']:
            assert not b['bills'] and not t['bills']
        assert t['cart']==b['cart']and b['messages']==t['messages']
        assert not t['no_fit']or b['no_fit']or k in flags['false_reason']
        if t['bills']:assert k in flags['gain']and b['errors']==['miss']and t['valid']and not t['errors']
    chosen=dict(cases=len(observed),digest=detail['digest'],summary=detail['by']['total'])
    def retained(root,arm):
        R=D['R']
        src=inspect.getsource(R['main'])
        src=src.replace('    exec(compile(src,str(file),"exec"),ctx)',"""    src=src.replace('    earlier=read("final")[shop]','    earlier=chosen if shop=="outdoor"else read("final")[shop]')
    ctx.update(chosen=chosen)
    exec(compile(src,str(file),"exec"),ctx)""")
        src=src.replace('prior=read("previous")','prior=dict(read("previous"),outdoor=chosen)')
        src=src.replace('for name in ("fees","events"):','for name in ("events",):')
        src=src.replace('for name in ctx["SHOPS"]:','for name in ctx["SHOPS"]:\n        if name=="continuity":continue')
        env=dict(R,chosen=chosen)
        exec(src,env)
        return env['main'](root,arm)
    src=inspect.getsource(D['main'])
    call='retained=ctx["main"](root,arm)'
    assert src.count(call)==1
    env=dict(D,check_retained=retained,continuity=continuity)
    exec(src.replace(call,'retained=check_retained(root,arm)'),env)
    answer=env['main'](root,arm)
    assert answer['retained']['outdoor']==C['H'](chosen)
    return answer
if __name__=='__main__':print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2]),'proof95'),sort_keys=True))
