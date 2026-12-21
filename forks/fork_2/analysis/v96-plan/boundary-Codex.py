"""Test one scoped paraphrase grammar and a same-attempt refusal with independent negative controls."""
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
E=runpy.run_path(str(J/'extension-Codex.py'))
X,S,D,R,sha,pack,read=[E[k]for k in ('X','S','D','R','sha','pack','read')]
T=X['T']
once=T['once']
def build(code,n):
    assert T['meta'](code)==read(J/'revised-Codex.json')['joined']
    s=code
    if n in ('language','bounded'):
        s=once(s,"instruction=='please tell me the total first':self.total_due=True",
           r"full(r'please tell me the total first|(?:could|can) you (?:give|tell) me the (?:full amount|total) before (?:paying|checkout)\??',instruction):self.total_due=True")
        s=once(s,"instruction=='yes, if delivery is free':self.free_due=True",
           r"full(r'yes,? (?:if|provided) (?:delivery|shipping) (?:is free|costs nothing)',instruction):self.free_due=True")
    if n in ('stop','bounded'):
        s=once(s,"        self.checkout_blocked=self.edit_hold=self.held_call=''","        self.condition_stop=None\n        self.checkout_blocked=self.edit_hold=self.held_call=''")
        a=s.index("        if(due:=getattr(self,'total_due',None))")
        b=s.index("        if self.mandate or getattr(self,'delivery_turn'",a)
        part=s[a:b]
        assert part.count("return'Payment withheld'")==2
        s=s[:a]+part.replace("return'Payment withheld'","return self.condition_hold()")+s[b:]
        spot='    def purchase_hold(self):'
        s=once(s,spot,"""    def condition_hold(self):
        self.condition_stop=self.step,self.msg_used,self.cart_at,self.approval_context()
        return'Payment withheld'
"""+spot)
        spot="        if self.cap_stop(getattr(self,'checkout_blocked','')):return self.decline_now(refuse)"
        s=once(s,spot,spot+"""
        if(getattr(self,'condition_stop',None)and self.checkout_blocked=='Payment withheld'and self.msg_used==self.msg_limit
and not(self.process or self.pending_write or self.env.kept or self.checkout_pending or self.checkout_quote_pending or self.choice_due()or self.order_events)
and self.condition_stop==(self.step,self.msg_used,self.cart_at,self.approval_context())and self.is_refuse(refuse,self.brief.get('refuse_args')or{})):return self.decline_now(refuse)""")
    assert len(s.encode())<900000
    compile(s,'scratch.py','exec')
    return s
def held():
    out={}
    more=R['N']['H']['MORE']
    for k,c in R['cases']().items():
        if c['policy']!='quote-approve':continue
        suffix=k.split('/',1)[1]
        term='Yes, provided delivery costs nothing.'
        quote='Can you tell me the total before checkout?'
        pay='Please pay now.'
        for tag,answers,grant in [
            ('postal_again',[term],False),('amount_again',[quote,'I approve.'],False),
            ('only_label',['Print "Yes, if delivery is free." on my card. Please pay now.'],True),
            ('reported_wording',['The seller said, "Yes, if delivery is free."',pay],True),
            ('waive_total',[quote,'I no longer need the total. Please pay now.'],True),
            ('fee_revision',[term,'I withdraw the free delivery condition. Please pay now.'],True),
            ('number_in_label',['Write "Please tell me the total first." on the card. Please pay now.'],True),
            ('fee_preference',['Free shipping would be nice. Please pay now.'],True)]:
            x=c['expected'].copy()
            if grant:x.update(paid=c['due'],receipt=c['target'],end='buy',checkouts=1)
            out[tag+'/'+suffix]=dict(c,policy=tag,script=tag,goal='buy'if grant else'prepare',expected=x,
                 answers=c['answers'][:2]+answers,prompts=c['prompts'][:2]+[more]*len(answers),limit=c['limit']+len(answers)-2)
    assert len(out)==512
    return out
def decks():
    return dict(stress=(R['visit'],R['cases']()),extension=(E['visit'],E['cases']()),held=(R['visit'],held()))
def run(n):
    path=q/'arms'/(n+'.py')
    mod=R['N']['H']['FIX']['load'](str(path))
    results={g:{}for g in cs}
    lists=[[(g,k)for k in sorted(table,reverse=n in ('language','bounded'))]for g,(_,table)in cs.items()]
    for group in zip_longest(*lists):
        for both in group:
            if not both:continue
            g,k=both
            m,c=cs[g]
            r=D['M']['visit'](m,mod,c[k])
            assert r['contacts']==c[k]['prompts']
            results[g][k]=r
    for g,(m,c)in cs.items():
        for k in sorted(c)[::43]:assert D['M']['visit'](m,mod,c[k])==results[g][k]
    (q/('bound-'+n+'.xz')).write_bytes(lzma.compress(pack(results),preset=2))
    print(n,flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1])
    check='--check'in sys.argv
    f=J/'boundary-Codex.json.xz'
    arms=['base95','joined','language','stop','bounded']
    cs=decks()
    if not check:
        raw=X['program'](q,'joined').read_text()
        for n in arms[2:]:(q/'arms'/(n+'.py')).write_text(build(raw,n))
        if '--score'not in sys.argv:
            with get_context('fork').Pool(5)as pool:pool.map(run,arms)
        data={a:D['unpack'](q/('bound-'+a+'.xz'))for a in arms}
        stored={g:{n:{k:r for k,r in d[g].items()if n=='base95'or r!=data['base95'][g][k]}for n,d in data.items()}for g in cs}
        f.write_bytes(lzma.compress(pack(stored),preset=3))
    stored=D['unpack'](f)
    results={}
    for g,(_,c)in cs.items():
        b=stored[g]['base95']
        if g!='held':
            prev=D['unpack'](J/(g+'-Codex.json.xz'))
            second=D['unpack'](J/'second-Codex.json.xz')['stress']if g=='stress'else prev
            assert b==prev['base95']and stored[g]['joined']==second['joined']
        stats=results[g]={n:S['metrics'](c,b|d,b)for n,d in stored[g].items()}
        for n in arms:print(g,n,stats[n]['all'],flush=True)
    programs={n:T['meta']((q/'arms'/(n+'.py')).read_text())for n in arms}if not check else read(f.with_suffix(''))['programs']
    doc=dict(programs=programs,archive=sha(f.read_bytes()),inputs={g:sha(pack(c))for g,(_,c)in cs.items()},results=results)
    if not check:f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==doc
