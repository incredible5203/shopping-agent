"""B2. Preposed appraisal word + purchase command, honest whole label, limit 3: which need an extra message?"""
from common import *
WORDS=['Great','Perfect','Lovely','Awesome','Excellent','Wonderful','Nice','Fab','Superb','Splendid','Cool','Fantastic','Brilliant','Sweet','Amazing','Neat','Terrific','Marvellous','Outstanding','Gorgeous','Beautiful','Fine','Alright','Okay','Sure','Right','Yay','Wow','Ace','Smashing']
for name,target in TARGETS:
    extra=[];fail=[]
    for wd in WORDS:
        first=f'{wd}, place the order.'
        w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w,first=first:first if len(w.messages)==1 else 'Yes.')
        r=run(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'yes'))
        kind='W' if any(is_withdrawal(m) for m in w.messages) else 'M' if len(w.messages)>1 else ''
        if len(w.messages)>1: extra.append(wd+'('+kind+')')
        if not w.purchases: fail.append(wd)
    print(f'[{name}] "<word>, place the order." extra message for {len(extra)}/{len(WORDS)}: {extra}; no purchase: {fail}')
