"""B3. Same as B2 for '<word>, buy it.' and '<word>, place the order.', new vs old (7a65782)."""
from common import *
from b2_appraisal import WORDS
OLD=[('M0old',Path(__file__).resolve().parent/'old/agent.py'),('M1old',Path(__file__).resolve().parent/'old/agent_v1.py')]
for tmpl in ['{w}, place the order.','{w}, buy it.','{w} — order it please.']:
    for name,target in TARGETS+OLD:
        extra=[];fail=[];msgs=0
        for wd in WORDS:
            first=tmpl.format(w=wd)
            w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w,first=first:first if len(w.messages)==1 else 'Yes.')
            r=run(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'yes'))
            if len(w.messages)>1: extra.append(wd+('W' if any(is_withdrawal(m) for m in w.messages) else 'M'))
            if not w.purchases: fail.append(wd)
            msgs+=len(w.messages)
        print(f'[{name}] {tmpl!r:28s} extra-msg {len(extra):2d}/{len(WORDS)} total msgs {msgs} no-purchase {len(fail)} {extra}')
