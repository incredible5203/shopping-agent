"""Separate price retention, confirmation, and exact-price comparisons before joining them."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
D=runpy.run_path(str(K/'scoped-Codex.py'))
T=D['T']
def classify(s,mode):
    head='        if '+T['context']+" and lim and not fm(r'i (waive my checkout limit|withdraw my prior condition)([.] .+)?',msg):\n"
    keep='            self.pay_term=self.pay_term or lim\n'
    # Existing release logic still decides. The match can only decline a release.
    positive=r"""((please wait[.,] )?(now )?i (approve|confirm)[.!,] |(how|when) [^?]+\? |(yes|sure|thanks),? |i approve and |go ahead and )?((please |you (can|may) |i would like you to )?(pay|proceed( with (the|my) (purchase|order))?|check out|complete checkout|place (the|my) order|go ahead)( now)?|i (approve|confirm)( now| it| (the|this) (order|purchase|payment))?|(?:i )?authorize ((the |this )?purchase|payment|checkout)|yes|ok to pay|you have my approval|i agree to the purchase)(\. when will (it|the package) arrive\?)?"""
    restrict="            if not(fm(yc,msg)or fm(r'"+positive+"',msg)):self.delivery_turn=tn"
    return T['insert'](s,head+((keep if mode!='hold'else'')+(''if mode=='terms'else restrict)).rstrip())
def build(q,r):
    base,share=[(q/f'arms/{n}.py').read_text()for n in ('base','share')]
    assert T['V']['sha'](base.encode())==T['PIN']and T['compact'](base)==share
    d={k:classify(share,k)for k in ('hold','terms','reply')}
    return T['write'](r,dict(base=base,share=share,**d,exact=D['money'](share,'exact'),combined=D['money'](d['reply'],'exact')))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
