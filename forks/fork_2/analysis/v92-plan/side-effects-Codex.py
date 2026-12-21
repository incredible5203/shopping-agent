"""Test edit scope, revised choices, blanket price restoration and waiver wording separately."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import json,lzma,sys,runpy
study=None
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'dialogue-Codex.py'))
T,sha,pack=G['T'],G['sha'],G['pack']
C=runpy.run_path(str(J.parent/'v90-plan/cart-cross-Codex.py'))
def test(s,gate):
    anchor='            if self.cart_lines:\n                self.note_exclusions(words)'
    rule=r"""            if turn==1 and direct and topic and not(self.process or events)and full(r'(please |you may )pay for the current contents( now)?\. leave (the|my) (cart|basket) alone',instruction)"""
    if gate=='suffix':rule+=r"""and re.search(r'\. leave (the|my) (cart|basket) alone$',brief)"""
    else:
        rule+=r"""and full(r'(?:please )?(?:buy|order) '+Runtime.order_pattern(self)+r'\. (?:wait for my (?:permission|approval)|i must sign off first)(?:\. do not (?:pay|check out) if the (?:cost|total) exceeds [0-9]{1,9} us cents){1,2}(?:\. '+self.recipient+r')?\. leave (the|my) (cart|basket) alone(?:\. '+self.recipient+r')?',brief)"""
    return T['once'](s,anchor,rule+':self.cart_pause=True\n'+anchor)
def baskets(n):
    if n=='tape':
        return C['H'],C['cases'](),G['unpack'](C['J']/'cart-cross-Codex.json.xz')['wait']
    m,cs=G['cases'](n)
    pick={k:v for k,v in cs.items()if v['script'] in ('current','preserve','separate','stronger','renew-color','revised','renewed','literal','shortage')}
    return m,pick,G['control'](n)
def locks():
    s=T['build']('terms92')
    return dict(base91=T['base'],terms92=s,suffix=test(T['base'],'suffix'),bound=test(T['base'],'bound'),joined=test(s,'bound'))
def changes():
    anchor='            if self.cart_lines:\n                self.note_exclusions(words)'
    price='            if active and not self.pay_term:self.pay_term=active\n'
    hold=r"""            if direct and topic and not(self.process or events)and full(r'please use the [\w -]+ instead\. wait for my approval',instruction):self.delivery_turn,self.delivery_term=turn,active
"""
    waiver="""            if direct and topic and 'waive my checkout limit'in instruction:self.delivery_turn,self.delivery_term=turn,active
"""
    result={}
    for name,r in dict(unchanged='',pause=hold,retain=price,both=price+hold,mention=waiver).items():
        result[name]=T['once'](T['base'],anchor,r+anchor)
    result['combined']=T['once'](T['build']('terms92'),anchor,price+hold+anchor)
    return result
def revisions(n):
    m,cs=G['cases'](n)
    return m,{k:c for k,c in cs.items()if c['script'] in (
         'renewed','revised','requoted','waive-condition','waive-question','literal','after-waiver','double-waiver',
         'real-waiver','waived','waived-twice-grant','unknown-combined','unknown-revised','same-words','greater','later-ok',
         'unknown-release','credit-grant','nested','waiver','approved','event','bill','pending','inclusive','exclusive','delayed')},G['control'](n)

def sources():return locks()if study=='basket'else changes()
def panel(n):return baskets(n)if study=='basket'else revisions(n)
def run(job):
    n,q=job
    m,cs,b=panel(n)
    out={}
    for name,s in sources().items():
        f=q/f'{n}-{name}.py'
        f.write_text(s)
        pair=(m['H']if n in ('paper','studio')else m)['FIX']['load'](str(f))
        rows={k:json.loads(pack(m['visit'](pair,c)))for k,c in cs.items()}
        out[name]={k:r for k,r in rows.items()if r!=b[k]}
        if name in ('base91','terms92','unchanged'):assert not out[name],(n,name,len(out[name]))
        print(n,name,len(cs),len(out[name]),flush=True)
    (q/(n+'.json')).write_bytes(pack(out))
def compare(q):
    names=['tape','paper','studio','field']if study=='basket'else ['new','studio','paper']
    archive=q/f'{study}-Codex.json.xz'
    if q!=J:
        with get_context('fork').Pool(3,maxtasksperchild=1)as pool:pool.map(run,[(n,q)for n in names],chunksize=1)
        archive.write_bytes(lzma.compress(pack({n:json.loads((q/(n+'.json')).read_bytes())for n in names})))
    data=G['unpack'](archive)
    results={}
    for n in names:
        m,cs,b=panel(n)
        if study=='revision':assert not data[n]['unchanged']
        else:assert not data[n]['base91']and not data[n]['terms92']and data[n]['bound']==data[n]['joined']
        issues=G['faults']if n=='paper'else m['H']['issues']if n=='studio'else m['issues']
        results[n]=dict(inputs=sha(pack(cs)),baseline=sha(pack({k:b[k]for k in cs})),groups={})
        for name,delta in data[n].items():
            groups=results[n]['groups'][name]={}
            for k,c in cs.items():
                a=b[k]
                row=delta.get(k,a)
                x,y=issues(c,a),issues(c,row)
                for tag in ('all',c['script']):
                    groups.setdefault(tag,Counter()).update(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                        new=int(bool(set(y)-set(x))),edits=int(row['result']['writes']!=a['result']['writes']),
                        bought=int(bool(row['result']['paid'])),contacts=int(a['contacts']!=row['contacts']),
                        extra=int(any(v>a['effort'][f]for f,v in row['effort'].items())))
            print(n,name,groups['all'],flush=True)
    report=dict(results=results,archive=sha(archive.read_bytes()),sources={n:T['meta'](s)for n,s in sources().items()})
    file=q/f'{study}-Codex.json'
    if q==J:assert json.loads(file.read_bytes())==report
    else:file.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    study=sys.argv[2]
    assert study in ('basket','revision')
    compare(Path(sys.argv[1]).resolve())
