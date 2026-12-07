import sys, re
sys.path.insert(0,'.')
import tr
from collections import Counter
TIME=re.compile(r'\(\d+\.\d+s\)|\b\d+\.\d+s\b|cpu=[0-9.]+s|elapsed[=:]\s*[0-9.]+')
def norm(l):
    l=TIME.sub('',l)
    l=re.sub(r'/tmp/[^\s"\']*','<TMP>',l)
    return l.rstrip()
def zipdiff(inv, width=230, cut=None, maxn=400, agg=False):
    a=tr.console('control',inv).splitlines()[1:]; b=tr.console('current',inv).splitlines()[1:]
    out=[]
    if len(a)!=len(b):
        out.append(f'## line counts differ {len(a)} vs {len(b)}')
    n=0
    pairs=Counter()
    for x,y in zip(a,b):
        nx,ny=norm(x),norm(y)
        if nx!=ny:
            if cut:
                nx=re.split(cut,nx)[0]; ny=re.split(cut,ny)[0]
            if agg: pairs[(nx[:width],ny[:width])]+=1; continue
            n+=1
            if n<=maxn: out.append('- '+nx[:width]); out.append('+ '+ny[:width])
    if agg:
        for (x,y),k in pairs.most_common(): out.append(f'[{k}x]\n- {x}\n+ {y}')
    return '\n'.join(out)
if __name__=='__main__':
    inv=int(sys.argv[1]); cut=sys.argv[2] if len(sys.argv)>2 and sys.argv[2] else None
    agg=len(sys.argv)>3
    print(zipdiff(inv, cut=cut, agg=agg))
