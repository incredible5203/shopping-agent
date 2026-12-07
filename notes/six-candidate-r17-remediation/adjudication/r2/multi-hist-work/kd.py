import sys, re, difflib
sys.path.insert(0,'.')
import tr, zd
from collections import Counter
def key(l, ntok):
    return ' '.join(l.split()[:ntok])
def keydiff(inv, ntok=2, width=220, cut=None, agg=False, skip=None):
    a=[zd.norm(x) for x in tr.console('control',inv).splitlines()[1:]]
    b=[zd.norm(x) for x in tr.console('current',inv).splitlines()[1:]]
    if skip:
        a=[x for x in a if not re.search(skip,x)]; b=[x for x in b if not re.search(skip,x)]
    ka=[key(x,ntok) for x in a]; kb=[key(x,ntok) for x in b]
    sm=difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    out=[]; pairs=Counter()
    for op,i1,i2,j1,j2 in sm.get_opcodes():
        if op=='equal':
            for i,j in zip(range(i1,i2),range(j1,j2)):
                if a[i]!=b[j]:
                    x,y=a[i],b[j]
                    if cut: x=re.split(cut,x)[0]; y=re.split(cut,y)[0]
                    if x==y: continue
                    if agg: pairs[(x[:width],y[:width])]+=1
                    else: out.append('- '+x[:width]+'\n+ '+y[:width])
        else:
            for i in range(i1,i2): out.append('-! '+a[i][:width])
            for j in range(j1,j2): out.append('+! '+b[j][:width])
    if agg:
        for (x,y),k in pairs.most_common(): out.append(f'[{k}x]\n- {x}\n+ {y}')
    return '\n'.join(out)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('inv',type=int); p.add_argument('--n',type=int,default=2); p.add_argument('--cut'); p.add_argument('--agg',action='store_true'); p.add_argument('--skip'); p.add_argument('--w',type=int,default=220)
    a=p.parse_args()
    print(keydiff(a.inv,a.n,a.w,a.cut,a.agg,a.skip))
