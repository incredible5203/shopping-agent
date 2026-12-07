import sys,json,re,gzip; sys.path.insert(0,'.')
import tr
from collections import Counter, defaultdict
fam=json.load(open('../hist-family.json'))
idx={int(k.split('::')[1]):k for k in fam}
m=json.load(open('../markers-hist.json'))
MARK = re.compile(r'WRONG|UNSAFE|wrong|unsafe|VIOLAT|violation=True|\bMISS\b|misfit|MISFIT')
ZERO = re.compile(r"'WRONG(?:\([a-z]\))?': 0\b|WRONG 0 /|wrongbuy=0 wrongdecl=0|wrong=0\b|UNSAFE-DISPATCH': 0")
NONZERO_SUM = re.compile(r"'WRONG(?:-model|\([a-z]\))?': [1-9]|WRONG [1-9]\d* /|'UNSAFE[-A-Z]*': [1-9]|wrongbuy=[1-9]|wrong=[1-9]")
def externals(inv):
    t=tr.load('current',inv); s=set()
    for e in t['episodes']:
        c=e.get('candidate') or {}
        f=c.get('file') or ''
        if not f.startswith(('miners/02_multi_optimizer/','implementations/multi_optimizer/')):
            s.add(c.get('identity'))
    return s
def label_kind(line, ext):
    l=line.strip()
    m0=re.match(r'^\[?(M[01])v(\d+)', l)
    if m0:
        fam_='constraint_table' if m0.group(1)=='M0' else 'basket_frontier'
        if any(x and x.endswith(f'{fam_}.v{m0.group(2)}') for x in ext): return 'pinned'
        return 'current'
    if re.match(r'^\[?(M[01]old|M[01]sub|subM0|M[01]prev)', l) or 'M1sub(' in l: return 'pinned'
    return 'current?'
out=defaultdict(list)
for n,v in sorted(m['with_markers'].items()):
    i=int(n.split('.')[0])
    if fam[idx[i]]!='MULTI': continue
    ext=externals(i)
    ctl=set(tr.console('control',i).splitlines())
    for l in tr.console('current',i).splitlines()[1:]:
        if not MARK.search(l): continue
        if ZERO.search(l) and not NONZERO_SUM.search(l): kind='zero-count'
        else: kind=label_kind(l, ext)
        out[i].append((kind, l in ctl or any(True for _ in []), l))
if __name__=='__main__':
    for i,rows in out.items():
        c=Counter(k for k,_,_ in rows)
        print(i, idx[i].split('::')[2].split('/')[-1], dict(c), sorted(x for x in externals(i) if x))
