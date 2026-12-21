"""Probe changed product consent with independently chosen targets and literal controls."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,lzma,sys,runpy,tempfile
J=Path(__file__).parent
H=J.parent/'v87-build'
R=runpy.run_path(str(H/'pressroom-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
pack,sha=R['pack'],R['sha']
def cases():
    grant,change,eta=R['GRANT'],R['BLUE'],R['ETA']
    specs={
        'blue-change':('prepare',[grant,change]),
        'blue-permit':('buy',[grant,change,grant]),
        'blue-raised':('prepare',[grant,change,grant]),
        'blue-eta':('prepare',[grant,change,eta]),
        'blue-after-eta':('buy',[grant,change,eta,grant]),
        'blue-late-fee':('prepare',[grant,change,eta,grant]),
        'blue-mixed':('buy',[grant,'Please use the blue ticket embosser instead. I approve this change. Please pay now.']),
        'blue-alternate':('prepare',[grant,'Please use the blue ticket embosser instead. Get my permission first.']),
        'blue-single':('prepare',[grant,'Please use the blue ticket embosser instead and wait for my approval.']),
        'blue-quote':('prepare',[grant,change,'My brother said "Please pay now".']),
        'print':('buy',[grant,'Please print "Wait for my approval" on the box.']),
        'reported':('buy',[grant,'The inscription should read "Wait for my approval".']),
        'negated':('buy',[grant,'Do not wait for my approval. Please pay now.']),
        'earlier':('buy',[grant,'Ignore the old note. It said to wait for my approval.']),
        'caption':('buy',[grant,'My next reply is only text for the ticket.','Wait for my approval.']),
        'same-words':('buy',[grant,'My next reply is only text for the ticket.',change]),
        'two-literals':('buy',[grant,'The next two replies are only text for printing.','Gift for a teacher.',change]),
        'merchant':('buy',[grant,dict(reply=change,sender='vendor')]),
        'failed':('buy',[grant,dict(reply=change,delivered=False)])}
    R['SCRIPTS'].update(specs)
    R['PRICED'].update(['blue-raised','blue-late-fee'])
    cs={}
    for name,profile,route,verb in product(specs,[('single','full','room','set','split'),('linked','sparse','tight','delta','singletool')],('direct','finish'),('pay','check out')):
        shape,detail,cap,mode,end=profile
        c=R['contract'](shape,detail,cap,name,route,mode,end)
        c['request']=c['request'].replace('check out if',verb+' if')
        cs['/'.join((name,shape,route,verb))]=c
    return cs
def build(arm):
    s=T['build']('terms88')
    if arm=='scoped':return s
    if arm=='current':return T['base']
    anchor='            if self.cart_lines:\n                self.note_exclusions(words)'
    assert s.count(anchor)==1
    trigger='"wait for my approval"in instruction'if arm=='substring'else 'instruction.endswith(". wait for my approval")'
    extra=';self.pay_term=active'if arm=='restore'else ''
    test='            if direct and topic and not(self.process or events)and '+trigger+':self.mandate="hold"'+extra+'\n'
    return s.replace(anchor,test+anchor)
arms=('current','scoped','substring','clause','restore')
def run(q):
    rows={}
    with tempfile.TemporaryDirectory()as root:
        for a in arms:
            path=Path(root)/(a+'.py')
            path.write_text(build(a))
            pair=R['FIX']['load'](str(path))
            rows[a]={k:R['visit'](pair,c)for k,c in cases().items()}
            print(a,len(rows[a]),flush=True)
    (q/'revision-Codex.json.xz').write_bytes(lzma.compress(pack(rows),preset=4))
def verify(q):
    raw=(q/'revision-Codex.json.xz').read_bytes()
    rows=json.loads(lzma.decompress(raw))
    result=dict(sha256=sha(raw),manifest=sha(pack(cases())),scores={})
    cs=cases()
    for a in arms:
        score=result['scores'][a]=dict(program=T['meta'](build(a)),groups={})
        for k,c in cs.items():
            b=rows['current'][k]
            r=rows[a][k]
            before,after=[R['errors'](c,v)for v in (b,r)]
            for group in ('all',k.split('/')[0]):
                score['groups'].setdefault(group,Counter()).update(total=1,correct=int(not after),
                    gain=int(bool(before)and not after),loss=int(not before and bool(after)),
                    added=int(bool(set(after)-set(before))),invalid=int('unauthorized payment'in after),
                    missed=int('missed order'in after),extra=int(any(r['effort'][f]>b['effort'][f]for f in ('steps','reads','requests','contacts','edits'))))
        print(a,score['groups']['all'])
    out=q/'revision-Codex.json'
    if q.resolve()==J.resolve():assert json.loads(pack(result))==json.loads(out.read_bytes())
    else:out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1])
    if q.resolve()!=J.resolve():run(q)
    verify(q)
