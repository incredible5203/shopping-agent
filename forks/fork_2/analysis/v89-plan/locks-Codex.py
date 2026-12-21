"""Scoped stop checks and complete direct authorizations against a broad opening change."""
from collections import Counter
from itertools import product
from multiprocessing import get_context
from pathlib import Path
import runpy,lzma,json,sys,tempfile
F=Path('forks/fork_2')
J=Path(__file__).parent
H=F/'analysis/v88-build/meridian-Codex.py'
m=runpy.run_path(str(H))
sha,pack=m['sha'],m['pack']
A=m['ARRIVE']
C='You may pay for the current contents now. Leave my cart alone.'
G='You may change the basket and pay now.'
E='Please edit my cart only.'
TERMS={
 'question':('keep',[A]),
 'current':('current',[C]),
 'both':('buy',[G]),
 'edit':('prepare',[E]),
 'price-current':('keep',[C],7),
 'price-both':('prepare',[G],7),
 'later-both':('buy',[A,G]),
 'later-current':('current',[A,C]),
 'later-edit':('prepare',[A,E]),
 'later-both-fee':('prepare',[A,G],7),
 'later-current-fee':('keep',[A,C],7),
 'seller':('keep',[dict(reply=G,sender='merchant')]),
 'lost':('keep',[dict(reply=G,delivered=False)]),
 'payers':('keep',['I will pay myself.']),
 'two-questions':('keep',[A,'When would it arrive?']),
 'revoke':('keep',[G,'Do not edit my cart. Do not pay.'])}
PROFILES=['one','held','short','surplus','linked','held-pair']
def cases():
    table={}
    for (i,p),script,verb,recipient,command in product(enumerate(PROFILES),TERMS,('pay','check out'),(False,True),('delta','exact')):
        goal,answers,*fee=TERMS[script]
        ep=m['contract'](p,'current',verb,command,'shared'if i%2 else'double','direct'if command=='delta'else'finish')
        if not recipient:ep['request']=ep['request'].removesuffix(' This order is for my partner.')
        if goal=='current':goal='buy'if ep['initial']==ep['target']else'keep'
        due=ep['due']
        target=ep['initial']if goal=='keep'else ep['target']
        pay=goal=='buy'
        ep.update(goal=goal,answers=answers,fee=7 if fee else 0,script=script,
            limit=ep['limit']+len(answers)-1+2*bool(fee),prompts=[m['Q']]+[m['AGAIN']]*(len(answers)-1),
            expected=dict(cart=target,end='buy'if pay else'refuse',receipt=target if pay else{},paid=due if pay else 0,
            writes=m['offer'](target,ep['initial'],command=='delta')))
        k='/'.join([script,p,'pay'if verb=='pay'else'checkout','addressed'if recipient else'plain',command])
        table[k]=ep
    return table
def change(src,old,new):
    assert src.count(old)==1
    return src.replace(old,new)
def variant(src,name):
    if name=='v88':return src
    if name=='early':
        src=change(src,"if len(self.items)==1 and self.request_scope()=='stop'else[]",'')
        return change(src,"self.mandate=self.request_scope()or('hold'","self.mandate='stop'if getattr(self,'basket_clause',0)else self.request_scope()or('hold'")
    line='            if self.cart_lines:\n                self.note_exclusions(words)'
    block=r"""            if turn==1 and topic and direct and not(self.process or events or self.mandate or self.held_grant)and full(r'when (will|would) (it|the order|my order) arrive\??|(you may |please )pay for the current contents( now)?\. leave (the|my) (cart|basket) alone',instruction)and(m:=full(r'(?:buy|order) '+Runtime.order_pattern(self)+r'\. (?:wait for my (?:approval|permission)|i must sign off first)\. do not (?:pay|check out) if the (?:cost|total) exceeds ([0-9]{1,9}) us cents\. leave (?:my|the) (?:cart|basket) alone(?:\. '+self.recipient+r')?',brief)):
                self.cart_pause=True
                if instruction.startswith('when '):self.delivery_turn,self.delivery_term=turn,(int(m[1]),False)
                else:self.pay_term=int(m[1]),False
"""
    if name=='continuous':
        block=change(block,'turn==1 and topic',"(turn==1 or getattr(self,'delivery_turn',-1)==turn-1)and topic")
    return change(src,line,block+line)
ARMS=('v88','early','reply','continuous')
def execute(job):
    file,arm=job
    mod=m['FIX']['load'](str(file))
    rows={}
    for k,c in cases().items():
        try:rows[k]=m['visit'](mod,c)
        except Exception:print(k,arm);raise
    print(arm,sha(pack(rows)),flush=True)
    return rows
def collect(src,out):
    base=src.read_bytes()
    assert (len(base),sha(base))==m['PINS']['v88']
    pins={}
    with tempfile.TemporaryDirectory()as tmp:
        jobs=[]
        for arm in ARMS:
            file=Path(tmp)/f'{arm}.py'
            raw=variant(base.decode(),arm).encode()
            pins[arm]=[len(raw),sha(raw)]
            file.write_bytes(raw)
            jobs.append((file,arm))
        print(pins,flush=True)
        with get_context('fork').Pool(2)as pool:rows=pool.map(execute,jobs)
    (out/'locks-Codex.json.xz').write_bytes(lzma.compress(pack(dict(cases=cases(),rows=dict(zip(ARMS,rows)),sources=pins)),preset=4))
def score(raw):
    doc=json.loads(lzma.decompress(raw))
    kinds=doc['sources']
    assert kinds['v88']==list(m['PINS']['v88'])
    cs,rows=doc['cases'],doc['rows']
    assert set(rows)==set(ARMS) and pack(cs)==pack(cases()) and len(cs)==768
    result=dict(sha256=sha(raw),harness=sha(H.read_bytes()),sources=kinds,contracts=len(cs),executions=len(cs)*len(rows),arms={})
    for arm,records in rows.items():
        assert records.keys()==cs.keys()
        groups={}
        record=dict(gains=[],losses=[],changed=[],adverse={},extra={},added={},prompt_changes=[],contacts=[])
        for key,c in cs.items():
            previous,r=rows['v88'][key],records[key]
            stats,err=m['inspect'](c,r)
            old=m['issues'](c,previous)
            if old and not err:record['gains'].append(key)
            if err and not old:record['losses'].append(key)
            if r['actions']!=previous['actions']:record['changed'].append(key)
            if worse:=[k for k,x in r['result'].items()if x!=previous['result'][k]and x!=c['expected'][k]]:record['adverse'][key]=worse
            if new:=sorted(set(err)-set(old)):record['added'][key]=new
            if extra:=[k for k,x in r['effort'].items()if x>previous['effort'][k]]:record['extra'][key]=extra
            if previous['local']!=r['local']:record['prompt_changes'].append(key)
            if previous['contacts']!=r['contacts']:record['contacts'].append(key)
            for group in ('all',*key.split('/')):
                groups.setdefault(group,Counter()).update(stats)
        record['groups']=groups
        result['arms'][arm]=record
    arms=result['arms']
    assert len(arms['early']['losses'])==80 and len(arms['early']['added'])==128
    for name in ('reply','continuous'):
        r=arms[name]
        assert not any(r[k]for k in('losses','contacts','prompt_changes','adverse','extra','added'))
        assert r['groups']['all']['legal']==112 and set(r['changed'])==set(r['gains'])
        assert all(rows[name][k]['actions']==rows['v88'][k]['actions']for k in cs
                   if cs[k]['goal']==m['BUY']and not m['issues'](cs[k],rows['v88'][k]))
    assert len(arms['continuous']['gains'])==212
    return json.loads(pack(result))
def report(dest,check=False):
    data=score((dest/'locks-Codex.json.xz').read_bytes())
    summary=dest/'locks-Codex.json'
    if check:assert json.loads(summary.read_bytes())==data
    else:summary.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    for n,r in data['arms'].items():
        print(n,*[r['groups']['all'][k]for k in('correct','prohibited','forbidden_ops','legal','missed')],
              {x:len(v)for x,v in r.items()if x!='groups'})
        print('bad',r['losses'][:3],list(r['extra'])[:3],list(r['added'])[:3])
    for key in TERMS:
        print(key,*[tuple(data['arms'][n]['groups'][key][k]for k in ('correct','prohibited','forbidden_ops'))for n in ARMS])
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha(H.read_bytes())=='6f31cdd0b0abd1e4353ce78f509c3f56064b31b3c17cba21ee0b7a7ece997443'
    if sys.argv[1:]==['--archive']:report(J,True)
    else:
        folder=Path(sys.argv[1])
        folder.mkdir(exist_ok=True,parents=True)
        collect(Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v88.py',folder)
        report(folder)
