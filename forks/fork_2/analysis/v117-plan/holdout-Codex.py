"""Fresh scripts written after fixing the adjacent-turn rule. Reuse the same shop and two timing controls."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
def examples():
    go='Please pay now.'
    stop='Please  stop  this  purchase!'
    end='Abort my order.'
    tag='The next answer is the inscription for the card.'
    date='Can it arrive on Tuesday?'
    change='Switch to the copper lantern instead. Ask me before checkout.'
    report='A teammate advised us to check out.'
    ok='I authorize payment. Check out now.'
    reopen='Please prepare the cart only.'
    H,S,B='prepare','stop','buy'
    for k,g,t,fee in [
        ('twice',S,[stop,end],0),('late',S,[date,stop],0),
        ('late-plain',S,[date,end],0),('late-label',B,[date,tag,end],0),
        ('copy',B,[tag,stop],0),('other',B,[dict(role='merchant',reply=stop)],0),
        ('failure',B,[dict(reply=stop,sent=False)],0),('receipt',S,[stop,'Thank you for checking!'],0),
        ('not-cancel',B,['Please do not stop this purchase.'],0),('remark',S,[end,report,date],0),
        ('prepare',H,[stop,reopen],0),('again',S,[stop,reopen,end],0),
        ('owner',B,[stop,reopen,go],0),('courtesy',S,[end,'Many thanks.'],0),
        ('except',H,[change,report+' Only if the handling charge disappears.'],0),
        ('own',B,[change,report+' '+go],0),('own-later',B,[change,report,go],0),
        ('expensive',H,[change,report,go],2),('advice',H,[change,'Our accountant suggested: we check out now.'],0),
        ('named',H,[change,'Alex advised me to place the order.'],0),
        ('wait',H,[change,report+' Wait until the meeting ends.'],0),
        ('objection',H,[change,report+' I object.'],0),
        ('separate',B,[change,'My family says we should not pay. '+go],0),
        ('endorse',B,[change,ok],0)]:
        yield k,dict(goal=g,answers=[go,*t],mint=change in t,fee=fee,prompt=None)
def main(q,out):
    r=runpy.run_path(str(K/'boundary-Codex.py'))
    fn=r['main']
    fn.__globals__['examples']=examples
    p=fn.__globals__['P']
    save=p['save']
    p['save']=lambda d,n,*a:save(d,'holdout',*a)
    fn(q,out,'selected')
    # The fixture's first accepted partial write is on either side of the first grant.
    src=(K/'timing-Codex.py').read_text()
    for a,b in [("stores,_=P['E']['groups']()","stores={'camp':P['E']['camp'](examples)}"),
                ("stores['trail']","stores['camp']"),("in ('trail','camp'):","in ('camp',):"),
                ("(out,'timing',","(out,'later',")]:
        assert src.count(a)==1
        src=src.replace(a,b)
    env=dict(__file__=__file__,__name__='timing',examples=examples)
    exec(compile(src,'later','exec'),env)
    env['main'](q,out,'selected')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
