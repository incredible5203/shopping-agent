"""Independent race-52 reply classifier and held-pair machinery (no fork_2 code).
Generic pools (reply text in >=5 tasks) -> pacing / no preference / confused by hand-written regexes over the 91 pools
(replies_census.out). Non-generic -> requirement; property = earliest task-category attribute key named in the reply
(the key before ' of the ' wins); item = category named after ' of the ', else the only category, else the message's item."""
import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
import re, ast
NOPREF=re.compile(r"no opinion|no view|no leaning|no stake|haven't a favourite|all the same to me|never given|not given it a thought|nothing in mind|skip that|blank slate|would have had an opinion|nothing in my kitchen|leave that (open|part)|any of them|happy with any|as happy with one|whichever|neutral|not set on anything|either side|no wind blowing|no notion|not to fuss|ask the cat|pet notion|content with whatever|in your hands",re.I)
PACING=re.compile(r"question|one matter|single matter|first matter|one topic|single item per round|in turn|in order and|one at a|each as it comes|space (them|out)|hold back the others|one handle|first one for now|ask only one thing|stack|one-burner",re.I)
def key(t): return re.sub(r'\s+',' ',str(t).strip().lower())
def norm(s): return re.sub(r'[^a-z0-9]+',' ',str(s).lower()).strip()
def toks(s): return {w.rstrip('s') for w in norm(s).split() if w not in ('and','for','the','of','or','a')}
def attr_keys(d):
    out=set()
    for k in ('particulars','details_table'):
        v=d.get(k)
        if isinstance(v,str):
            for part in re.split(r';\s*',v):
                if '=' in part: out.add(part.split('=',1)[0].strip().lower())
    v=d.get('attributes')
    if isinstance(v,str):
        try: v=ast.literal_eval(v)
        except Exception: v=None
    if isinstance(v,dict): out|={str(k).lower() for k in v}
    out|={k.replace('_',' ') for k in out}
    return {k for k in out if k and len(k)<40}
def build():
    D,R,by,T,info=load()
    spread=collections.defaultdict(set)
    for r in R:
        for s,m,rep,nt in r['msgs']: spread[key(rep)].add(r['task'])
    catkeys=collections.defaultdict(set)
    for (fam,p),d in info.items():
        c=cat_of(info,fam,p)
        if c: catkeys[(fam,c)]|=attr_keys(d)
    def cats_of_task(t): return sorted({cat_of(info,T[t]['family'],p) for p in T[t]['acc']}-{None})
    def msg_item(msg,cats):
        if len(cats)==1: return cats[0]
        mt=toks(msg); best=None; sc=0
        for c in cats:
            ct=toks(c)
            if not ct: continue
            s=len(ct&mt)/len(ct)
            if s>sc: best,sc=c,s
        return best if sc>=0.5 else None
    def klass(rep):
        if rep.startswith('ERROR') or rep=='None': return 'error'
        if len(spread[key(rep)])>=5:
            if NOPREF.search(rep): return 'no preference'
            if PACING.search(rep): return 'pacing'
            return 'confused'
        return 'requirement'
    def props_in(text,keys):
        low=' '+norm(text)+' '; hits=[]
        for k in sorted(keys,key=len,reverse=True):
            nk=norm(k)
            i=low.find(' '+nk+' ')
            if i>=0 and not any(nk in h[1] for h in hits): hits.append((i,nk))
        return [k for i,k in sorted(hits)]
    for r in R:
        t=r['task']; fam=r['family']; cats=cats_of_task(t)
        allkeys=set().union(*[catkeys[(fam,c)] for c in cats]) if cats else set()
        r['rep']=[]; r['heard']=set()
        for s,m,rep,nt in r['msgs']:
            k=klass(rep); item=None; prop=None
            mi=msg_item(m,cats) if cats else None
            asked=props_in(m.split('?')[0],catkeys[(fam,mi)] if mi else allkeys)
            if k=='requirement' and cats:
                mo=re.search(r"\b([a-z][a-z0-9 /&'-]{0,40}?) of (?:the |your )?([a-z][a-z0-9 ,/&'-]{2,60})",rep.lower())
                if mo:
                    ic=msg_item(mo.group(2),cats) if len(cats)>1 else cats[0]
                    pk=props_in(mo.group(1),catkeys[(fam,ic)] if ic else allkeys)
                    if ic and pk: item,prop=ic,pk[-1]
                if not prop:
                    ic=mi or (cats[0] if len(cats)==1 else None)
                    pk=props_in(rep,catkeys[(fam,ic)] if ic else allkeys)
                    if pk:
                        prop=pk[0]
                        if ic is None:
                            own=[c for c in cats if prop in {norm(x) for x in catkeys[(fam,c)]}]
                            ic=own[0] if len(own)==1 else None
                        item=ic
                if item and prop: r['heard'].add((item,prop))
            r['rep'].append(dict(step=s,msg=m,rep=rep,cls=k,item=item,prop=prop,mitem=mi,asked=asked))
    held={}
    for t,g in by.items():
        n=collections.Counter(x for r in g for x in r['heard'])
        held[t]={x for x,c in n.items() if c>=2}
    return D,R,by,T,info,held
if __name__=='__main__':
    D,R,by,T,info,held=build()
    c=collections.Counter(x['cls'] for r in R for x in r['rep']); print('reply classes field',c)
    unres=sum(1 for r in R for x in r['rep'] if x['cls']=='requirement' and not (x['item'] and x['prop']))
    print('requirement replies unresolved (no item/prop):',unres)
    ex=[(r['task'],x['msg'][:60],x['rep'][:100]) for r in R for x in r['rep'] if x['cls']=='requirement' and not (x['item'] and x['prop'])]
    for e in ex[:25]: print('   ',e)
    for t in sorted(T):
        if T[t]['shape']>1 and T[t]['npass']>0: print(t,T[t]['family'][:6],'shape',T[t]['shape'],'field',T[t]['npass'],sorted(held[t]))
    for ag in ('train','sasu_v8','Curlew2'):
        for f in ('w-8e8a','w-0a1d','w-b8a5'):
            rr=[r for r in R if r['agent']==ag and r['family'].startswith(f)]
            cc=collections.Counter(x['cls'] for r in rr for x in r['rep']); tot=sum(cc.values())
            print(ag,f,{k:f'{v/tot:.0%}' for k,v in sorted(cc.items())},tot)
