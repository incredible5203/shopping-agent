"""Exercise a new store with several independent seller changes after approval. Keep the actual sale and observed proof."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,itertools
J=Path(__file__).resolve().parent
E=runpy.run_path(str(J.parent/'v119-plan/conditions-Codex.py'))
R=runpy.run_path(str(J.parent/'v121-plan/replay-Codex.py'))
def build():
    source=(J.parent/'v87-build/pressroom-Codex.py').read_text()
    for a,b in [('ticket embosser','work lamp'),('relief die','spare bulb'),('Museum print room','Workshop'),
                ('museum supply room','electrical desk'),('Hand tools','Lamps'),('Die plates','Bulbs'),
                ('p-d31ca2 p-71eb63 p-f98257 p-cdb311 p-34fd92','beam33 beam34 glow56 glow57 cover64'),
                ('SpeakToCurator','ConsultMember'),('OrderPieces','ConfirmSale'),('MovePieces','AmendItems'),
                ('SetPieces','SetCount'),('ReviewTray','SeeItems'),('ReviewTray','SeeItems'),('FEE=23','FEE=17')]:
        source=source.replace(a,b)
    point="    if c['fee_change']:"
    inject="""    if c['change'] in ('replacement','quantity','empty','cost','stock','new-line'):
        if c['change']=='replacement':shop.cart={DIE:1}
        if c['change']=='quantity':shop.cart={MACHINE:2}
        if c['change']=='empty':shop.cart={}
        if c['change']=='new-line':shop.cart[STRAP]=1
        if c['change']=='cost':shop.items[MACHINE]['price']+=1
        if c['change']=='stock':
            shop.items[MACHINE]['in_stock']=False
            ep.absorb(deepcopy(shop.items[MACHINE]))
        show()
        note('changed')
"""
    assert source.count(point)==1
    source=source.replace(point,inject+point)
    env=dict(__name__='study',__file__=str(J.parent/'v87-build/pressroom-Codex.py'))
    exec(compile(source,'workshop','exec'),env)
    return env
def main(q,out,*arms):
    api=build()
    rows={};totals={};inputs={}
    for change,detail,mode,route,ending in itertools.product(
        ('same','replacement','quantity','empty','cost','stock','new-line','decline','later-stop','fee','transport','merchant'),
        ('full','sparse'),('set','delta'),('direct','finish'),('singletool','split')):
        key='/'.join([change,detail,mode,route,ending])
        pay='Please pay now.'
        replies=[pay,'Please cancel my order.','Please prepare the basket only.',pay]
        if change=='later-stop':replies.append('Please cancel my order.')
        if change=='transport':replies[-1]=dict(reply=pay,sent=False)
        if change=='merchant':replies[-1]=dict(reply=pay,role='merchant')
        amount=api['STOCK'][api['MACHINE']][2]+api['FEE']
        inputs[key]=dict(change=change,mode=mode,route=route,ending=ending,detail=detail,answers=replies,
          request=f'Order one work lamp. I must sign off first. Do not pay if the total exceeds {amount} US cents.',
          prompts=['Shall I place your order?']*len(replies),units=[1],scheduled=False,targets={api['MACHINE']:1},
          fee_change=int(change=='fee'),reject=change=='decline',cap=18,limit=amount)
    for arm in arms:
        p=q/f'arms/{arm}.py'
        assert E['sha'](p.read_bytes())==json.loads((q/'meta.json').read_text())[arm]['sha256']
        pair=api['FIX']['load'](str(p))
        rows[arm]={}
        totals[arm]={}
        for key,c in inputs.items():
            v=json.loads(E['pack'](api['visit'](pair,c)))
            z=v['result']
            paid=bool(z['charge'])
            assert z['end']and v['effort']['steps']<=c['cap']
            wrong=paid and (z['receipt']!=c['targets'] or z['charge']>c['limit'] or c['change']in
                            ('stock','transport','merchant','later-stop','decline'))
            correct=not wrong and (paid or c['change']!='same')
            rows[arm][key]=dict(visit=v,wrong=wrong,correct=correct)
            for n in ('all',c['change']):
                totals[arm].setdefault(n,Counter()).update(n=1,correct=int(correct),paid=int(paid),wrong=int(wrong),
                                  invalid_edit=int(c['change']=='later-stop'and bool(z['accepted'])))
        print(arm,totals[arm]['all'],{k:v['wrong']for k,v in totals[arm].items()if v['wrong']},flush=True)
    E['save'](out,'transition',dict(inputs=inputs,rows=rows),dict(by=totals,programs={a:json.loads((q/'meta.json').read_text())[a]for a in arms}))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
