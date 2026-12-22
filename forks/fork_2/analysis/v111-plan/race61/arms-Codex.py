"""Generate disposable controls in a caller-supplied scratch directory."""
from pathlib import Path
import hashlib, json, sys

N = Path(__file__).resolve().parent
F = N.parents[2]
pins = dict(base110='9be35dde69725042b2e8a665a91749a4b5bed3452a63072fb5c96023d3505b7f',
            guard='9a15836e3a84bcaafaba5231aa9cd8c44bd203850b0d06d439eb28c06355a2c2')
sha = lambda b: hashlib.sha256(b).hexdigest()

def once(s, mark, addition):
    assert s.count(mark) == 1
    return s.replace(mark, addition + mark)

# A narrow literal recovery. Never replace an existing interpretation.
literal = r"""        if _n(self.items)==1 and not(m:=self.items[0]).musts and m.name and not(brief.get('lookups')or brief.get('wishes')):
            if h:=_f(r'(?:please )?(?:buy|get|order|i need) (?:an? )?'+_e(m.name)+r'(?: with |\. )([a-z]+)(?:: ([\w-]+)| ((?:at most|at least|under|over) \d+(?:\.\d+)? ?[a-z]+))\.?',self.request.strip(),_i):
                if not _s(r'\b(any|optional|none|no|not|price|budget|quantity|qty|total|and|or|if|unless|prefer|without)\b',h[0],_i):m.musts.append(h[1]+': '+(h[2]or h[3]))
"""
# Integer cross multiplication keeps decimal boundaries exact.
bounds = r"""            if _n(pairs)==1 and _w(pairs[0][0])==_w(prop):
                u=r'(\d{1,12})(\.\d{1,12})? ?(GB|MB|gb|mb)'
                a=_f('(at least|at most|under|over) '+u,value)
                if a:
                    b=_f(u,pairs[0][1].strip())
                    if not b:return False
                    def v(i,f,k):
                        f=(f or'')[1:]
                        return int(i+f)*10**(12-_n(f)+3*(k[0].lower()=='g'))
                    x,y=v(*a.groups()[1:]),v(*b.groups())
                    return {'at least':y>=x,'at most':y<=x,'under':y<x,'over':y>x}[a[1]]
"""

pilot = bounds
bounds = bounds.replace("""                if a:
                    b=_f(u,pairs[0][1].strip())
                    if not b:return False""","""                z=pairs[0][1].strip()
                if a and _f(u+'/s',z):return False
                if a and(b:=_f(u,z)):""")

wide_literal,wide_bounds=literal,bounds
literal=literal.replace(' ?[a-z]+',' ?(?-i:GB|MB|gb|mb)')
bounds=bounds.replace('(at least|at most|under|over)', '((?i:at least|at most|under|over))').replace('[a[1]]','[a[1].lower()]')

def change(s, parts):
    if 'wide' in parts:
        s=once(s,'        became=self.merge_twins()\n',wide_literal)
        s=once(s,'            return any(_near_within(value,v)is True for _,v in pairs)\n',wide_bounds)
    if 'pilot' in parts:
        s=once(s,'            return any(_near_within(value,v)is True for _,v in pairs)\n',pilot)
    if 'literal' in parts:
        s=once(s,'        became=self.merge_twins()\n',literal)
    if 'bounds' in parts:
        s=once(s,'            return any(_near_within(value,v)is True for _,v in pairs)\n',bounds)
    return s

def main(q):
    meta=json.loads((q/'meta.json').read_text())
    for arm,pin in pins.items():
        raw=(q/'arms'/f'{arm}.py').read_bytes()
        assert sha(raw)==pin
        if arm=='base110':
            assert all((F/p).read_bytes()==raw for p in ('agent_v110.py','agent.py','dist/agent.py'))
        for label,parts in dict(wide=['wide'],pilot=['literal','pilot'],literal=['literal'],bounds=['bounds'],joint=['literal','bounds']).items():
            data=change(raw.decode(),parts).encode()
            compile(data,'<comparison>','exec')
            name=('pre_' if arm=='base110' else '')+label
            meta[name]=dict(bytes=len(data),room=899999-len(data),sha256=sha(data))
            print(name,len(data))
            (q/'arms'/f'{name}.py').write_bytes(data)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')

if __name__=='__main__':main(Path(sys.argv[1]))
