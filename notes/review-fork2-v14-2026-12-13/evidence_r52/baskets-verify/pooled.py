"""Pooled task sign tests across races 50-52 (task ahead/behind counts from sev_races.out and vb2.out)."""
from math import comb
def sp(a,b):
    n=a+b;k=min(a,b); return min(1,2*sum(comb(n,i) for i in range(k+1))/2**n)
sev={'r50':(1,4),'r51':(3,6),'r52':(4,6)}; one={'r50':(7,6),'r51':(2,6),'r52':(6,9)}
for nm,d in (('several',sev),('one',one)):
    a=sum(x[0] for x in d.values()); b=sum(x[1] for x in d.values()); print(nm,'pooled tasks ahead',a,'behind',b,'p=%.3f'%sp(a,b))
print('several runs pooled train',9+13+15,'/',32+40+52,'sasu',14+18+17,'/',32+40+52)
print('r52 unused-signature tasks 7-0 p=%.3f; r51 8-0 p=%.3f'%(sp(7,0),sp(8,0)))
print('w-8e8a shape-3 tasks sasu ahead 4-0 p=%.3f'%sp(0,4))
