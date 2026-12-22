"""Trace from agent_main and, separately, through seller reapproval with the original fixture."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
A=K.parent
N=A/'v124-plan'
R=runpy.run_path(str(K/'replies-Codex.py'))
T=R['R']['T']
E=runpy.run_path(str(A/'v119-plan/conditions-Codex.py'))
X=runpy.run_path(str(N/'entry-Codex.py'))
def main(q,out):
    inputs,check=R['original']('orders')
    W=runpy.run_path(str(N/'watch-Codex.py'))
    W['main'].__globals__['X']=dict(X,original=lambda _:dict(inputs=inputs,rows=dict(combined=check)))
    W['main'](q,out,'combined')
    api,_,_=E['air']()
    class Shop(api['Pressroom']):
        def __init__(s,c):
            super().__init__(c)
            for record in s.items.values():record['attributes']['material']='steel'
    api['Pressroom']=Shop
    watch=T['adapt'](N/'watch-Codex.py',[
        ("out=R['X']['run'](pair,case,'live')","out=visit(pair,case)"),
        ("    assert track[0][:2]==['agent_main','call']and track[-1][:2]==['agent_main','return']","    assert any(r[0]=='apply_instruction'for r in track)"),
        ("gate_msgs checkout_terms","gate_msgs checkout_terms swap_at waived_swap delivery_term price_reply order_events term_turn grant_note reply_failed spending_limits"),
        ("src tn ev hd approval","src tn ev hd approval pe changed pc marked pay ok signed raw kn txt value cap actual_unit required_unit"),
        ("record_spending apply_instruction","record_spending spending_hold payable_amount apply_instruction")])
    watch['visit']=api['visit']
    paths={}
    rows={n:E['raw'](out/(n+'-Codex.json.xz'))for n in ('separate','fresh','shifts','language')}
    for arm in ('base','combined'):
        pair=api['FIX']['load'](str(q/f'arms/{arm}.py'))
        for label in ('separate/before/0','separate/brief/1','separate/grant/1','separate/future/0','separate/copy/-1',
                      'fresh/defer-first/0','fresh/defer-last/0','fresh/waiver/1','fresh/new-strict/0','fresh/condition/1',
                      'shifts/renew/0','shifts/signed/0','shifts/shop/0','shifts/lost/0','language/non0/0','language/grant0/1'):
            name,key=label.split('/',1)
            key+='/full/direct'
            c=rows[name]['inputs'][key]
            v,lines=watch['run'](pair,c)
            assert v==rows[name]['rows'][arm][key]['visit'],label
            assert v==json.loads(E['pack'](api['visit'](pair,c)))
            paths[arm+'/'+label]=dict(observed=v,steps=lines,expected=c['pay'],answers=c['answers'])
    E['save'](out,'replacement',paths,dict(n=len(paths)))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
