import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle, re, collections
HERE=os.path.dirname(os.path.abspath(__file__))
CONFUSED=re.compile(r"can't follow|another way|missed the sense|simplif|not following|technical bits|lost my place|back up a bit|didn't register|double dutch|what did you mean|what did that mean|quite at sea|what do you mean|come again|greek|lost you|pardon|muddle|break (that|it) down|explain|one ear|maths exam|more coffee|easier way|everyday language|year four|long words|caught half|scrambled|run that past|try again|give me (that|it) (again|once more)|didn't follow|didn't catch|say that again|put it again|simpler|plain english|what was that|struggling here|in english|over my head|lost me|went over|baffled|confus|not with you|tongue-twister|jargon|riddle|meant for someone|that one again|once more", re.I)
PACING=re.compile(r"answer the first|just the first bit|page by page|three questions in a breath|two questions|first on its own|one query|give me the first|one subject|one matter|one thing at a|split that up|in turns|after i've answered|put the next one|wait for my answer|one at a time|one question at|one by one|one go|one topic|answer this first|one after the other|take them one|bit at a time|single question|one bite|piecemeal|one item at|separately", re.I)
NOPREF=re.compile(r"leave that open|zero opinion|no bother which|haven't really thought|nowt in my head|more opinions on that|anything'll do|nothing springs to mind|not fussed|no particular wish|neither here nor there|leave it open|pick freely|happy with|whatever|no opinion|take it or leave|anything goes|any of them|no say|don't mind|can't say i mind|not got a favourite|i'm open|nothing's jumping|no preference|pick whichever|pick anything you like$|not something i've|what's the usual|common pick|most people|whichever|either way|all the same|doesn't matter|no strong|i'm easy|up to you|your call|surprise me|choose|carry on|ticking boxes|whatever's usual|big thing", re.I)
def q_props(m):
    if not m: return None, []
    t=m.strip()
    mm=re.search(r"[Ww]hat (.+?) would you like(?: for (?:the |your )?(.+?))?\?", t)
    item=None; props=[]
    if mm:
        props=re.split(r",\s*(?:or\s+)?|\s+or\s+", mm.group(1)); item=mm.group(2)
    else:
        mm=re.search(r"[Ff]or (?:the |your )?(.+?), what (.+?) would you like", t)
        if mm: item=mm.group(1); props=re.split(r",\s*(?:or\s+)?|\s+or\s+", mm.group(2))
    return item, [p.strip().lower() for p in props if p.strip()]
def reply_kind(r, props_vocab):
    if not r: return 'none'
    low=r.lower()
    named=[p for p in props_vocab if re.search(r'\b'+re.escape(p)+r'\b', low)]
    if PACING.search(r) and not named: return 'pacing'
    if CONFUSED.search(r) and not named: return 'confused'
    if named: return 'reveal'
    if NOPREF.search(r): return 'nopref'
    return 'other'
def analyse(eps):
    bytask=collections.defaultdict(list)
    for e in eps: bytask[e['task']].append(e)
    vocab={}
    for t,g in bytask.items():
        v=set()
        for e in g:
            for i,m,r in e['f']['msgs']:
                _,ps=q_props(m); v.update(p for p in ps if 2<len(p)<40)
                # also properties named in reveal templates
                if r:
                    for mm in re.finditer(r"(?:on|regarding|as for|about|where|sticking with \S+ when it comes to|when it comes to|in terms of|as far as|need|but|that|promise|sure|without \S+ in the) ([a-z][a-z ]{2,30}?) (?:of the|set to|simply has|must|comes|gets|matching|showing|sorted|,|;|goes|is concerned)", r.lower()):
                        pass
        vocab[t]=sorted(v, key=len, reverse=True)
    for e in eps:
        rows=[]
        for i,m,r in e['f']['msgs']:
            item,ps=q_props(m)
            k=reply_kind(r, vocab[e['task']])
            low=(r or '').lower(); taken=[]; named=set()
            for p in vocab[e['task']]:
                if re.search(r'\b'+re.escape(p)+r'\b', low) and not any(p in q for q in taken):
                    named.add(p); taken.append(p)
            rows.append({'step':i,'msg':m,'reply':r,'item':item,'props':ps,'kind':k,'named':named})
        e['dlg']=rows
    held={}
    for t,g in bytask.items():
        c=collections.Counter(p for e in g for row in e['dlg'] if row['kind']=='reveal' for p in row['named'])
        held[t]={p for p,n in c.items() if n>=2}
    return bytask, vocab, held
if __name__=='__main__':
    eps=pickle.load(open(os.path.join(HERE,'episodes50f.pkl'),'rb'))
    bytask,vocab,held=analyse(eps)
    pickle.dump({'held':held,'vocab':vocab,'dlg':{e['eid']:e['dlg'] for e in eps}},open(os.path.join(HERE,'dialog.pkl'),'wb'))
    it=pickle.load(open(os.path.join(HERE,'itemcount.pkl'),'rb'))
    for ag in ('train','sasu_v8','ORO8','Curlew2','paper'):
        g=[e for e in eps if e['agent']==ag]
        rows=[r for e in g for r in e['dlg'] if r['msg']]
        kinds=collections.Counter(r['kind'] for r in rows)
        nprops=collections.Counter(min(len(r['props']),4) for r in rows)
        # held coverage
        asked_held=0; heard_held=0; tot_held=0
        for e in g:
            H=held[e['task']]
            asked=set(p for r in e['dlg'] for p in r['props']); heard=set(p for r in e['dlg'] if r['kind']=='reveal' for p in r['named'])
            tot_held+=len(H); asked_held+=len(H&asked); heard_held+=len(H&heard)
        print(ag, 'questions',len(rows),'per-ep %.2f'%(len(rows)/len(g)), dict(kinds), 'props/question', dict(sorted(nprops.items())), 'mean %.2f'%(sum(len(r['props']) for r in rows)/len(rows)))
        print('    held props: total %d, asked %d (%.1f%%), heard %d (%.1f%%)'%(tot_held,asked_held,100*asked_held/tot_held,heard_held,100*heard_held/tot_held))
        for lab,cond in (('single',lambda e:it[e['task']]==1),('multi',lambda e:it[e['task']]>=2)):
            gg=[e for e in g if cond(e)]
            rr=[r for e in gg for r in e['dlg'] if r['msg']]
            th=sum(len(held[e['task']]) for e in gg); ah=sum(len(held[e['task']]&set(p for r in e['dlg'] for p in r['props'])) for e in gg); hh=sum(len(held[e['task']]&set(p for r in e['dlg'] if r['kind']=='reveal' for p in r['named'])) for e in gg)
            print('    %s: q=%d props/q %.2f kinds %s held %d asked %d heard %d'%(lab,len(rr),sum(len(r['props']) for r in rr)/max(1,len(rr)),dict(collections.Counter(r['kind'] for r in rr)),th,ah,hh))
