"""Hidden requirements revealed by shopper replies (task-fixed), parsed by template induction over the race's replies.
Prop = longest record fact key (agent-parsed) or asked-property phrase named in the reply; item = 'of the <section>';
value = the slot that differs between replies of the same template. Read-only."""
import sys; sys.dont_write_bytecode=True
import os, re, pickle, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
Q = re.compile(r"^What (.+?) would you like for the (.+?)\?\s*$", re.S)

def task_vocab(ver, eps):
    """fact keys + sections per task from the union of all episodes' observations, parsed by the agent's own code."""
    by=collections.defaultdict(list)
    for e in eps:
        if e['body']: by[e['task']].append(e)
    out={}
    for t,g in by.items():
        keys=set(); secs=set(); asked=set()
        for e in g:
            calls=E.calls_of(e['body'])
            ep,_=ver.loom(calls,60)
            E.feed(ep,calls,len(calls))
            for i,rec in ep.full.items():
                for k in (ver.m._fact_block(rec) or {}):
                    keys.add(re.sub(r'[_\s]+',' ',str(k).lower()).strip())
            for i,row in ep.rows.items():
                s=E.section_of(ep,i)
                if s: secs.add(s.lower())
            for c in calls:
                if c['role']=='ask' and c['msg']:
                    m=Q.match(c['msg'].strip())
                    if m:
                        for p in re.split(r",\s*|\s+or\s+", m.group(1)):
                            if p.strip(): asked.add(p.strip().lower())
        out[t]={'keys':keys,'sections':secs,'asked':asked}
    return out

def mask(r, voc):
    low=r
    props=sorted((voc['keys']|voc['asked']), key=len, reverse=True)
    secs=sorted(voc['sections'], key=len, reverse=True)
    for p in props:
        if len(p)<2: continue
        m=re.search(r'(?<![\w-])'+re.escape(p)+r'(?![\w-])', low, re.I)
        if not m: continue
        rest=low[m.end():]
        item=None
        for s in secs:
            if rest.lower().startswith(' of the '+s):
                item=s; break
        if item is None:
            mm=re.match(r' of the ([\w ,&/\'-]+?)(?= (?:must|comes|set|has|gets|simply|matching|department|is|goes|coming|to|that|as|with|showing|turning|landing|arriving|presented|stays|being|should|fails|sorted|from|i\'m)\b|[,.;?:])', rest, re.I)
            if mm: item=mm.group(1).lower()
        span_end=m.end()+(len(' of the '+item) if item else 0)
        return low[:m.start()]+'{P}'+low[span_end:], p, item
    return None, None, None

def induce(masked):
    """masked: list of strings with {P}. For each, value slot = between common prefix/suffix with its best partner."""
    def cp(a,b):
        n=0
        while n<min(len(a),len(b)) and a[n]==b[n]: n+=1
        return n
    out={}
    ms=sorted(set(masked))
    for a in ms:
        best=None
        for b in ms:
            if a==b: continue
            p=cp(a,b); s=cp(a[::-1],b[::-1])
            if p+s>=len(a) or p+s>=len(b): continue
            # snap to word boundaries
            while p>0 and a[p-1] not in ' ': p-=1
            while s>0 and a[len(a)-s] not in ' .,;?!': s-=1
            va=a[p:len(a)-s]; vb=b[p:len(b)-s]
            if '{P}' in va or '{P}' in vb or not va.strip(): continue
            key=(p+s, -abs(len(va.split())-len(vb.split())))
            # prefer partners whose values share no first or last word (avoid 'at most 7' vs 'at most 5.5')
            share=(va.split()[:1]==vb.split()[:1]) or (va.split()[-1:]==vb.split()[-1:])
            key=(not share,)+key
            if best is None or key>best[0]: best=(key,p,s,va)
        if best: out[a]=(a[:best[1]], best[3].strip(), a[len(a)-best[2]:])
    return out

def candidates(r, voc):
    """every (masked, prop, item) for every occurrence of every vocabulary prop in the reply"""
    out=[]
    props=sorted((voc['keys']|voc['asked']), key=len, reverse=True)
    secs=sorted(voc['sections'], key=len, reverse=True)
    for p in props:
        if len(p)<2: continue
        for m in re.finditer(r'(?<![\w-])'+re.escape(p)+r'(?![\w-])', r, re.I):
            rest=r[m.end():]
            for item in [s for s in secs if rest.lower().startswith(' of the '+s)][:1] + [None]:
                end=m.end()+(len(' of the '+item) if item else 0)
                out.append((r[:m.start()]+'{P}'+r[end:], p, item))
    return out

REF = re.compile(r"value (?:for|shown)|listing it|its page|the page|partner to|counterpart|designed to fit|perfect match for|level with|no lower than the figure|figure on the listing|defers to|points to", re.I)

def parse(r, voc, canon):
    best=None
    for m,p,item in candidates(r, voc):
        for (pre,suf),cnt in canon.items():
            if m.startswith(pre) and m.endswith(suf) and len(pre)+len(suf)<len(m):
                v=m[len(pre):len(m)-len(suf)].strip()
                if not v or '{P}' in v: continue
                key=(cnt, len(pre)+len(suf), len(p), item is not None)
                if best is None or key>best[0]: best=(key,p,item,v,(pre,suf))
    if not best: return None
    _,p,item,v,t=best
    return {'prop':p,'item':item,'value':v,'ref':bool(REF.search(v)),'template':t}
