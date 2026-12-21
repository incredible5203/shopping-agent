"""Cross the independent v85 buyer with a new schema and an explicit protected cart."""
from pathlib import Path
from itertools import product
from collections import Counter
import sys,runpy,json,lzma
J=Path(__file__).parent
B=J.parent/'v85-build/blind-Codex.py'
T=runpy.run_path(str(J/'trials-Codex.py'))
def opening(s,mixed=False):
    # Provisional reading only while validating a locked price clause.
    def once(old,new):
        nonlocal s
        assert s.count(old)==1
        s=s.replace(old,new)
    once("def request_scope(self):","def request_scope(self,locked=False):")
    once("or getattr(self,'price_hold',False)and re.fullmatch(self.recipient,s)","or (locked or getattr(self,'price_hold',False))and re.fullmatch(self.recipient,s)")
    once("if len(self.items)==1 and self.request_scope()=='stop'else[]","if "+("" if mixed else "len(self.items)==1 and ")+"self.request_scope(True)=='stop'else[]")
    return s
def shop(style):
    code=B.read_text()
    if style=='implicit':
        assert code.count("'motion'")==4
        code=code.replace("'motion'","'verb_type'").replace('Place adds units and drop removes units.','Adjust a basket line.')
    g={'__name__':'weaver','__file__':str(B)}
    exec(compile(code,str(B),'exec'),g)
    return g
def inspect(root,style,arms):
    g=shop(style)
    cases={'/'.join((t,f,r,e)):g['protocol'](t,f,r,e)
           for r,f,e,t in product(g['RULES'],g['FORMS'],('direct','finish'),g['INTERFACES'])}
    if style=='implicit':cases={k:v for k,v in cases.items()if k.startswith('reversed/')}
    for a in arms:
        p=root/f'arms/{a}.py'
        src=T['build'](a) if a not in ('single','multiple')else opening(T['base'],a=='multiple')
        if a in ('single','multiple'):p.write_text(src)
        assert p.read_text()==src
        pair=g['FIX']['load'](str(p))
        rows={k:g['visit'](pair,v) for k,v in cases.items()}
        for k in list(rows)[::-13]:assert rows[k]==g['visit'](pair,cases[k])
        if a=='control':ref=rows
        changed=Counter()
        for k,v in rows.items():
            r=ref[k]
            if v==r:continue
            if r['errors']and not v['errors']:changed['gains']+=1
            if v['errors']and not r['errors']:changed['losses']+=1
            if set(v['errors'])-set(r['errors']):changed['new_error']+=1
            for key in ('paid','cart','writes','receipt'):
                if v['actual'][key]!=r['actual'][key]and v['actual'][key]!=cases[k]['expected'][key]:
                    changed['changed_bad_'+key]+=1
            if any(v['resources'][n]>x for n,x in r['resources'].items()):changed['more']+=1
        d=g['summarize'](rows)
        packed=lzma.compress(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
        (root/f'{style}-{a}.json.xz').write_bytes(packed)
        print(style,a,len(src.encode()),d['passed'],d['errors'],changed,flush=True)
if __name__=='__main__':
    assert __debug__
    inspect(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
