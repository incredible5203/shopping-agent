"""Keep the v73 history checks and compare later sign-off outcomes with the complete v95 outdoor history."""
from pathlib import Path
import lzma,runpy,inspect,sys,json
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
            verify=I['read'](A/'v95-build/lantern-Codex.json')
            old=inspect.getsource(lib['main'])
            assert old.count('assert not changes')==1
            env=dict(lib,expected_lamps={k:t for k,(b,t)in verify.items()})
            def confirm(label,b,t,arm):
                diff={k:[b[k],v]for k,v in t.items()if v!=b[k]}
                assert t.keys()==b.keys()
                assert diff==(I['read'](A/'v95-build/contacts-Codex.json')[str(label)]if arm=='terms96'else {})
                for k,(old,new) in diff.items():
                    assert not new['errors']and old['cart']==new['cart']and old['messages']==new['messages']
                    assert len(new['models'])<len(old['models'])and len(new['calls'])<=len(old['calls'])
                    assert not new['no_fit']and not old['bills']
                    assert bool(new['bills'])==(old['errors']==['miss'])==k.startswith('quoted/')
                    assert not new['bills']or new['valid']
                return b
            env.update(confirm=confirm)
            old=old.replace('assert items==expected,label','items=confirm(label,expected,items,arm)')
            exec(old.replace('assert not changes',"assert changes==(expected_lamps if arm=='terms96'else {})"),env)
            lib['main']=env['main']
        return module
    from types import SimpleNamespace
    env=dict(D,runpy=SimpleNamespace(run_path=load))
    exec(inspect.getsource(D['continuity']),env)
    return env['continuity'](root,arm)
def compare(root,ref,arm):
    assert arm=='terms96'and I['sha']((root/'arms/terms96.py').read_bytes())==I['PIN']
    assert I['sha']((ref/'arms/proof95.py').read_bytes())==I['BASE']
    prior=I['read'](A/'v95-build/outdoor-Codex.json')
    original=I['read'](ref/'outdoor-control.json')|prior['detail']['changes']
    assert C['H'](original)==prior['chosen']['digest']
    observed=C['run'](root/'arms/terms96.py',True)
    planned=json.loads(lzma.decompress((A/'v96-plan/full-Codex.json.xz').read_bytes()))['outdoor']
    assert observed==planned and original.keys()==observed.keys()
    detail=C['compare'](observed,original)
    t=detail['by']['total']
    assert t['cases']==256 and t['correct']==216 and t['requests']==3828 and t['no_fit']==140
    assert len(detail['changes'])==10
    for k,row in detail['changes'].items():
        old=original[k]
        assert old['no_fit']and not row['no_fit']and not old['bills']and not row['bills']
        assert old['calls'][:-1]==row['calls'][:-1]and row['models']==old['models'][:len(row['models'])]
        assert set(f for f in old if row[f]!=old[f])<={'calls','no_fit','models','reason'}
    (root/'outdoor-control.json').write_text(json.dumps(original,sort_keys=True))
    (root/'outdoor-detail.json').write_text(json.dumps(detail,sort_keys=True,indent=1)+'\n')
    chosen=dict(cases=len(observed),digest=detail['digest'],summary=t)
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
if __name__=='__main__':print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2]),'terms96'),sort_keys=True))
