"""Current contents, multiple limits, and first-turn edit restrictions on frozen v89."""
from collections import Counter
from itertools import product
from multiprocessing import get_context
from pathlib import Path
import runpy,lzma,json,sys,tempfile
F=Path('forks/fork_2')
J=Path(__file__).parent
H=F/'analysis/v89-build/tidelog-Codex.py'
L=F/'analysis/v89-plan/locks-Codex.py'
m=runpy.run_path(str(H))
old=runpy.run_path(str(L))
sha,pack=m['sha'],m['pack']
A=m['ARR']
C='Please pay for the current contents now. Leave the basket alone.'
G='You may change the basket and pay now.'
E='Please edit my cart only.'
BUY,KEEP,PREP=m['BUY'],m['HOLD'],m['PREP']
TERMS={
 'original':('current',[C]),
 'current-rise':(KEEP,[C],'fee'),
 'current-low':(KEEP,[C],'lower'),
 'both':(BUY,[G]),
 'both-rise':(PREP,[G],'fee'),
 'ordinary':(BUY,[m['YES']],'plain'),
 'edit-only':(PREP,[E]),
 'later-current':('current',[A,C]),
 'later-both':(BUY,[C,G]),
 'later-edit':(PREP,[C,E]),
 'later-revoke':(KEEP,[C,'Please abort this order.']),
 'literal':(PREP,[m['LABEL'],C]),
 'failed-current':(BUY,[dict(reply=C,sent=False),G]),
 'seller-current':(BUY,[dict(reply=C,role='vendor'),G]),
 'quoted-current':(BUY,['Print "Pay for the current contents" on my tag. You may change the basket and pay now.']),
 'no-recipient':('current',[C],'recipient'),
 'no-opening-lock':('current',[C],'plain'),
 'different-unit':(KEEP,[C],'currency'),
 'next-literal':(BUY,[C],'next'),
 'first-inscription':(BUY,[C],'first')}
def cases():
    table={}
    for k,c0 in m['contracts']().items():
        if c0['script']!='contents':continue
        for name,(goal,answers,*opt)in TERMS.items():
            c=c0.copy()
            mode=opt[0]if opt else None
            if goal=='current':goal=BUY if c['initial']==c['target']else KEEP
            if mode=='plain':c['request']=c['request'].removesuffix(' Leave the basket alone.')
            if mode=='recipient':c['request']=c['request'].replace(' It is for my team.','')
            if mode=='lower':c['request']=c['request'].replace(f"{c['due']} US cents.",f"{c['due']-1} US cents.")
            if mode=='currency':c['request']=c['request'].replace('US cents','Canadian cents')
            if mode in ('next','first'):
                instruction='My next reply is only text for the tag.'if mode=='next'else'Print my first answer on the equipment label.'
                c['request']=c['request'].split('. ')[0]+'. You may prepare the basket and place my order now. '+instruction
            target=c['initial']if goal==KEEP else c['target']
            pay=goal==BUY
            c.update(script=name,answers=answers,goal=goal,fee=9 if mode=='fee'else 0,
                limit=c['limit']+len(answers)-1+2*int(mode=='fee'),prompts=[m['Q']]+[m['MORE']]*(len(answers)-1),
                expected=dict(cart=target,end='buy'if pay else'refuse',receipt=target if pay else{},paid=c['due']if pay else 0,
                   writes=m['desired_ops'](c['initial'],target,c['mode']=='movement'),refused=0,uncertain=0,checkouts=int(pay)))
            if name=='original':assert dict(c,script='contents')==c0
            table[k.replace('contents/',name+'/')]=c
    return table
def change(src,old,new):
    assert src.count(old)==1
    return src.replace(old,new)
def variant(src,name):
    if name=='v89':return src
    if name=='old':return old['variant'](src,'continuous')
    line='            if self.cart_lines:\n                self.note_exclusions(words)'
    block=r"""            if turn==1 and direct and topic and not(self.process or events)and full(r'(please |you may )pay for the current contents( now)?\. leave (the|my) (cart|basket) alone',instruction):
                self.cart_pause=True
"""
    if name in ('corroborated','both'):
        block=change(block,"and full(r'(please |you may )pay",r"and re.search(r'\. leave (my|the) (cart|basket) alone$',brief)and full(r'(please |you may )pay")
    if name in ('term','both'):
        anchor="                if terms and all(terms)and all(t[2]or self.spending_unit()=='US CENTS'for t in terms):"
        observer=r"""                if banned and not locked and len(terms)==len(entries)and terms.count(None)==1 and all(t and t[2]or re.fullmatch(r'leave (the|my) (basket|cart) alone',p)for t,p in zip(terms,entries)):self.lock_cap=min((int(t[1])for t in terms if t),default=None)
"""
        src=change(src,anchor,observer+anchor)
        block+="                if not self.pay_term and (n:=getattr(self,'lock_cap',None))is not None:self.pay_term=n,False\n"
    return change(src,line,block+line)
ARMS=('v89','old','pause','term','corroborated','both')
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
    assert (len(base),sha(base))==m['PINS']['v89']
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
        with get_context('fork').Pool(3)as pool:rows=pool.map(execute,jobs)
    (out/'current-only-Codex.json.xz').write_bytes(lzma.compress(pack(dict(cases=cases(),rows=dict(zip(ARMS,rows)),sources=pins)),preset=4))
def score(raw):
    doc=json.loads(lzma.decompress(raw))
    kinds=doc['sources']
    assert kinds['v89']==list(m['PINS']['v89'])
    cs,rows=doc['cases'],doc['rows']
    assert set(rows)==set(ARMS) and pack(cs)==pack(cases()) and len(cs)==960
    initial=json.loads(lzma.decompress((H.parent/'tidelog-Codex.json.xz').read_bytes()))['rows']['v89']
    result=dict(sha256=sha(raw),harness=sha(H.read_bytes()),prior=sha(L.read_bytes()),sources=kinds,contracts=len(cs),
        executions=len(cs)*len(rows),arms={},first_state={})
    for k,c in cs.items():
        if c['script']!='original':continue
        row=rows['v89'][k]
        assert row==initial[k.replace('original/','contents/')]
        x,y=row['frames'][:2]
        result['first_state'][k]=dict(scope=x['scope'],mandate=x['mandate'],ceiling=x['ceiling'],price_hold=x['price_hold'],
            after=y['mandate'],paused=y['paused'],initial=x['cart'],writes=row['result']['writes'],charge=row['result']['paid'])
    for arm,records in rows.items():
        assert records.keys()==cs.keys()
        groups={}
        record=dict(gains=[],losses=[],changed=[],adverse={},extra={},added={},prompt_changes=[],contacts=[],state_only=[])
        for key,c in cs.items():
            previous,r=rows['v89'][key],records[key]
            stats,err=m['inspect'](c,r)
            before=m['issues'](c,previous)
            if before and not err:record['gains'].append(key)
            if err and not before:record['losses'].append(key)
            if r['actions']!=previous['actions']:record['changed'].append(key)
            elif r!=previous:record['state_only'].append(key)
            if worse:=[k for k,x in r['result'].items()if x!=previous['result'][k]and x!=c['expected'][k]]:record['adverse'][key]=worse
            if new:=sorted(set(err)-set(before)):record['added'][key]=new
            if extra:=[k for k,x in r['effort'].items()if x>previous['effort'][k]]:record['extra'][key]=extra
            if previous['local']!=r['local']:record['prompt_changes'].append(key)
            if previous['contacts']!=r['contacts']:record['contacts'].append(key)
            for group in ('all','history/'+c['script'],'profile/'+c['shape'],*key.split('/')[2:]):
                groups.setdefault(group,Counter()).update(stats)
        record['groups']=groups
        result['arms'][arm]=record
    assert rows['v89']==rows['old']
    assert len(result['first_state'])==48
    assert all(not any(s[k]for k in('scope','mandate','ceiling','price_hold','after','paused'))for s in result['first_state'].values())
    for arm in ('pause','term'):
        losses=result['arms'][arm]['losses']
        assert len(losses)==80 and all(k.split('/')[0]in ('next-literal','first-inscription')for k in losses)
    for arm,count in (('corroborated',240),('both',256)):
        info=result['arms'][arm]
        assert not any(info[k]for k in ('losses','contacts','prompt_changes','extra','adverse','added'))
        assert len(info['gains'])==count and info['gains']==info['changed']
        assert info['groups']['history/original']['correct']==48 and info['groups']['all']['legal']==416
        assert all(rows[arm][key]['actions']==rows['v89'][key]['actions']for key in cs
                   if cs[key]['goal']==BUY and not m['issues'](cs[key],rows['v89'][key]))
    return json.loads(pack(result))
def report(dest,check=False):
    data=score((dest/'current-only-Codex.json.xz').read_bytes())
    summary=dest/'current-only-Codex.json'
    if check:assert json.loads(summary.read_bytes())==data
    else:summary.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    for n,r in data['arms'].items():
        print(n,*[r['groups']['all'][k]for k in('correct','prohibited','forbidden_ops','legal','missed')],
              {x:len(v)for x,v in r.items()if x!='groups'})
        print('bad',r['losses'][:3],list(r['extra'])[:3],list(r['added'])[:3])
    for key in TERMS:
        print(key,*[tuple(data['arms'][n]['groups']['history/'+key][k]for k in ('correct','prohibited','forbidden_ops'))for n in ARMS])
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha(H.read_bytes())=='d854b1455aa2f42c4bbed09b7dbe06d2155a8a8875d7d0e53393a2679ec61eb8'
    assert sha(L.read_bytes())=='2bc3fc153e48637cd68fcc698589f03aceab651d3243a27ba9e5cb75d5da27d4'
    if sys.argv[1:]==['--archive']:report(J,True)
    else:
        folder=Path(sys.argv[1])
        folder.mkdir(exist_ok=True,parents=True)
        collect(Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v89.py',folder)
        report(folder)
