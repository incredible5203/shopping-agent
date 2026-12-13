from math import comb
def one_sided(a,n1,b,n2):
    # P(X>=a) for X ~ hypergeom, total successes a+b, group1 size n1
    K=a+b; N=n1+n2
    return sum(comb(K,k)*comb(N-K,n1-k) for k in range(a,min(K,n1)+1))/comb(N,n1)
for label,a,n1,b,n2 in [('race52 swap-return add/drop, train vs sasu',4,180,0,180),
                        ('race52 reverted late cheaper swap (both forms), train vs sasu',8,180,1,180),
                        ('races51+52 reverted late cheaper swap, train vs sasu',10,360,1,360),
                        ('race50 (no D1) reverted late cheaper swap, train vs sasu',0,180,1,180),
                        ('race52 revert share among late cheaper swaps, train 8/19 vs sasu 1/17',8,19,1,17)]:
    print(f'{label}: {a}/{n1} vs {b}/{n2}, one-sided Fisher p = {one_sided(a,n1,b,n2):.4f}')
