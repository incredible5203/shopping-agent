"""Hold the amount fixed and move only the buyer's ceiling across the observed charge."""
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
B=runpy.run_path(str(J/'boundary-Codex.py'))
T,R,D,S,E,X,sha,pack,read,once=[B[i]for i in ('T','R','D','S','E','X','sha','pack','read','once')]
arms=('base95','bounded','release','amount','guard96')
def variant(s,n):
    if n in ('release','guard96'):
        spot=':self.free_due=True\n'
        s=once(s,spot,spot+"""            elif eligible and getattr(self,'free_due',0)and instruction=='i withdraw the free delivery condition. please pay now':self.free_due=False
""")
    if n in ('amount','guard96'):
        spot='            if self.cart_lines:\n                self.note_exclusions(words)'
        s=once(s,spot,"""            if active and(getattr(self,'total_due',0)or getattr(self,'free_due',0)):
                self.duty_limit=min(active,getattr(self,'duty_limit',active),key=lambda z:(z[0],not z[1]))
"""+spot)
        spot="        if(due:=getattr(self,'total_due',None))"
        s=once(s,spot,"""        if(bound:=getattr(self,'duty_limit',None)):
            value=self.convert_money(*self.payable_amount(lines),'US CENTS')
            if value is None or value>bound[0]+1e-09 or bound[1]and value>=bound[0]-1e-09:return self.condition_hold()
"""+spot)
    assert len(s.encode())<900000
    compile(s,'scratch.py','exec')
    return s
def cases():
    source=R['cases']()
    out={}
    msg=R['N']['H']['MORE']
    for k,c in source.items():
        if c['policy']!='quote-approve':continue
        pos=k.split('/',1)[1]
        free='Yes, if delivery is free.'
        first='Please tell me the total first.'
        release='I withdraw the free delivery condition. Please pay now.'
        receipt='The order total is '+str(c['due'])+' US cents. May I place your order?'
        for name,answers,last,postage,go in [
             ('fee',[free],msg,0,True),('fee_release',[free,release],msg,37,True),
             ('quote_release',[first,'I no longer need the total. Please pay now.'],msg,37,True),
             ('delivered',[first,'I approve.'],receipt,37,True),
             ('seller',[free,dict(reply=release,sender='seller')],msg,37,False),
             ('lost',[free,dict(reply=release,delivered=False)],msg,37,False)]:
            due=c['due']-37+postage
            for diff in (-1,0):
                expected=c['expected'].copy()
                grant=go and diff==0
                if grant:expected.update(paid=due,receipt=c['target'],end='buy',checkouts=1)
                text=once(c['request'],str(c['due']+163)+' US cents',str(due+diff)+' US cents')
                prompts=c['prompts'][:2]+[msg]*(len(answers)-1)+[last]
                tag=name+str(diff)
                out[tag+'/'+pos]=dict(c,request=text,policy=tag,script=tag,answers=c['answers'][:2]+answers,prompts=prompts,
                    expected=expected,goal='buy'if grant else'prepare',postage=postage,due=due,limit=c['limit']+len(answers)-2)
    assert len(out)==768
    return out
def prepare(q):
    source=X['program'](q,'joined').read_text()
    bounded=B['build'](source,'bounded')
    assert bounded==(q/'arms/bounded.py').read_text()
    for n in arms[2:]:(q/f'arms/{n}.py').write_text(variant(bounded,n))
    result={n:T['meta']((q/f'arms/{n}.py').read_text())for n in arms}
    (J/'candidates-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
def run(n):
    p=q/f'arms/{n}.py'
    assert T['meta'](p.read_text())==read(J/'candidates-Codex.json')[n]
    mod=R['N']['H']['FIX']['load'](str(p))
    results={}
    for g,(m,c)in tables.items():
        if g not in ('limits','held')and n not in ('guard96','base95'):continue
        rows={}
        for k in sorted(c,reverse=n in ('bounded','guard96')):
            t=D['M']['visit'](m,mod,c[k])
            assert t['contacts']==c[k]['prompts']
            rows[k]=t
        results[g]=rows
        print(n,g,len(rows),flush=True)
    (q/('limits-'+n+'.xz')).write_bytes(lzma.compress(pack(results),preset=2))
if __name__=='__main__':
    q=Path(sys.argv[1])
    check='--check'in sys.argv
    tables=B['decks']()|dict(limits=(R['visit'],cases()))
    f=J/'limits-Codex.json.xz'
    if not check:
        if '--score'not in sys.argv:
            prepare(q)
            with get_context('fork').Pool(5)as pool:pool.map(run,arms)
        d={n:D['unpack'](q/('limits-'+n+'.xz'))for n in arms}
        stored={g:{n:{k:v for k,v in x[g].items()if n=='base95'or v!=d['base95'][g][k]}for n,x in d.items()if g in x}for g in tables}
        f.write_bytes(lzma.compress(pack(stored),preset=3))
    stored=D['unpack'](f)
    stats={}
    earlier=D['unpack'](J/'boundary-Codex.json.xz')
    for g,(m,c)in tables.items():
        b=stored[g]['base95']
        if g!='limits':assert b==earlier[g]['base95']
        if g=='held':assert stored[g]['bounded']==earlier[g]['bounded']
        stats[g]={n:S['metrics'](c,b|d,b)for n,d in stored[g].items()}
        for n,v in stats[g].items():print(g,n,v['all'],flush=True)
    doc=dict(programs=read(J/'candidates-Codex.json'),archive=sha(f.read_bytes()),inputs={g:sha(pack(c))for g,(_,c)in tables.items()},results=stats)
    if not check:f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==doc
