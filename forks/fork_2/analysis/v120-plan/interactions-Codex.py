"""Replay the regressions on each remedy alone and both. Preserve state at the time of each reply."""
from pathlib import Path
from collections import Counter
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
E=T['E']
def main(q,out):
    old=runpy.run_path(str(J.parent/'v111-plan/screen-Codex.py'))
    m,cs=old['E']['decks']()['studio'] if 'studio'in old['E']['decks']()else old['D']['K']['panel']('studio')[:2]
    old['baseline'].__globals__['extra']=old['E']['decks']()
    base=old['baseline']('studio')
    for k,(case,was,t)in E['raw'](T['B']/'screen-selected-Codex.json.xz')['studio'].items():
        assert case==cs[k]and base[k]==was
        base[k]=t
    assert len(cs)==2544
    arms=['base','repriced','single','keep','selected']
    summary={};data={}
    for arm in arms:
        p=q/'arms'/f'{arm}.py'
        assert E['sha'](p.read_bytes())==json.loads((q/'meta.json').read_text())[arm]['sha256']
        pair=old['Q']['load'](str(p))
        loom=pair[0].Loom
        def state(s):
            return {k:repr(vars(s).get(k,'<absent>'))for k in 'msg_used mandate pay_term cart_pause resumed_at cancelled_order tag_left copy_left cart_at delivery_turn'.split()}
        note=loom.note_reply
        def traced(s,*a,**kw):
            before=state(s)
            r=note(s,*a,**kw)
            events.append([before,state(s)])
            return r
        loom.note_reply=traced
        delta={};tally=Counter()
        for k in sorted(cs,reverse=True):
            c=cs[k]
            if 'literal-end/' not in k:continue
            events=[]
            z=old['D']['M']['visit'](m,pair,c)
            a=base[k]
            assert arm!='base'or a==z
            delta[k]=dict(answers=c['answers'],events=events,before=a['result'],after=z['result'])
            tally.update(n=1,different=int(a['result']!=z['result']),writes=int(a['result']['writes']!=z['result']['writes']))
        summary[arm]=tally
        data[arm]=delta
        print(arm,tally,flush=True)
    assert summary['repriced']['writes']==summary['keep']['writes']==48
    assert summary['single']['writes']==summary['selected']['writes']==0
    E['save'](out,'interaction',data,dict(by=summary))
    body=(J/'holdout-Codex.py').read_text()
    env=dict(__file__=str(J/'holdout-Codex.py'),__name__='paired')
    exec(body.replace("('base','previous','repriced','selected')","('base','keep','single','repriced','selected')").replace("out,'holdout'","out,'price-interaction'"),env)
    env['main'](q,out)
    r=E['raw'](out/'price-interaction-Codex.json.xz')['rows']
    assert r['keep']==r['selected']and r['single']==r['repriced']
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
