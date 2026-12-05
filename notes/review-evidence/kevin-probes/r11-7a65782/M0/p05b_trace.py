import sys
sys.argv=['x']
exec(open('p05_r10_nominal_variants.py').read().split('bad=0')[0])
for first in ['Yes, green one.','Okay, buy the green version.']:
    w,r=runcase(first,'whole',{'colour':'red'})
    print('==',first,'-> buys',w.purchases)
    for m,rep in zip(w.messages,w.replies): print('   Q:',m[:260]); print('   A:',rep)
