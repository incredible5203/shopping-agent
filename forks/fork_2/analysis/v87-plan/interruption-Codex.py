"""Intervene on delivery, expression, and intervening literal instructions after a stop."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import runpy,lzma,json,sys
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J.parent/'v86-build/orchard-Codex.py'))
def cases():
    stop=R['C']
    reinstate='Please refill my basket only.'
    block='Cancel my order.'
    tag='Please refill my basket only. My next reply is only text for a card.'
    label='Use my next answer as the text for the card.'
    failed=dict(reply=reinstate,delivered=False)
    vendor=dict(reply=reinstate,author='seller')
    specs={
        'wait':('stop',[stop,'Wait.']),
        'please':('stop',[stop,'Please wait.']),
        'again':('stop',[stop,reinstate,block]),
        'gap':('stop',[stop,reinstate,'How much is postage?',block]),
        'lost':('stop',[stop,reinstate,dict(reply='Yes',delivered=False),block]),
        'actor':('stop',[stop,reinstate,dict(reply=block,sender='customer')]),
        'card':('prepare',[stop,tag,block]),
        'failed-before-label':('prepare',[stop,tag,failed,block]),
        'vendor-before-label':('prepare',[stop,tag,vendor,block]),
        'literal':('prepare',[stop,reinstate,label,block]),
        'cancel-checkout':('prepare',[stop,reinstate,'Cancel checkout.']),
        'delivered':('stop',[stop,dict(reply=reinstate,delivered=True),block]),
        'nonbuyer':('stop',[stop,vendor,block]),
        'no-renewal':('stop',[stop,failed,block]),
        'buyer':('stop',[stop,dict(reply=reinstate,sender='buyer'),block])}
    R['CASES'].update(specs)
    return {'/'.join((form,case,route)):R['contract'](form,case,route,mode,kind)
        for form,case,(route,mode,kind) in product(('solo','mixed-spoken'),specs,
        (('explicit','quantity','shared'),('fallback','movement','split')))}
def main(q,check):
    visits=cases()
    path=q/'interruption-Codex.json.xz'
    names=('current','slim','pay','edit','together','confirmed','verified')
    if not check:
        rows={}
        for name in names:
            f=q/f'arms/{name}.py'
            assert f.read_text()==T['build'](name)
            pair=R['FIX']['load'](str(f))
            rows[name]={k:R['visit'](pair,c)for k,c in visits.items()}
        path.write_bytes(lzma.compress(json.dumps(dict(cases=visits,rows=rows),sort_keys=True).encode()))
    data=json.loads(lzma.decompress(path.read_bytes()))
    assert data['cases']==json.loads(json.dumps(visits))
    rows=data['rows']
    assert rows['current']==rows['slim']
    report={}
    for arm in names:
        good=lambda k,a:not rows[a][k]['errors']
        yes=[k for k in visits if good(k,arm)]
        loss=[k for k in visits if good(k,'current')and not good(k,arm)]
        gain=[k for k in yes if not good(k,'current')]
        more=[k for k in visits if any(x>rows['current'][k]['effort'][f]for f,x in rows[arm][k]['effort'].items())]
        new=[k for k in visits if set(rows[arm][k]['errors'])-set(rows['current'][k]['errors'])]
        print(arm,len(yes),len(gain),len(loss),loss[:3],len(new),len(more))
        report[arm]=dict(source=T['meta'](T['build'](arm)),correct=len(yes),losses=loss,gains=gain,more=more,new=new,
                      failed=[k for k in visits if k not in yes])
    out=dict(sha256=sha256(path.read_bytes()).hexdigest(),arms=report)
    dest=q/'interruption-Codex.json'
    if check:assert json.loads(dest.read_bytes())==out
    else:dest.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(J if sys.argv[1]=='--archive'else Path(sys.argv[1]),sys.argv[1]=='--archive')
