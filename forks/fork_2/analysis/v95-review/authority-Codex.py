"""Temporary edit-authority experiments on numbered v95. No source installation."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
from functools import lru_cache
import runpy,sys,json,lzma
A=Path(__file__).resolve().parent
J=A.parent/'v96-plan'
X=runpy.run_path(str(J/'checks-Codex.py'))
T,R,D,sha,pack,read=[X[k]for k in ('T','R','D','sha','pack','read')]
visit=D['M']['visit']
load=R['N']['H']['FIX']['load']
faults=D['G']['M']['faults']
once=T['once']
overlap=D['unpack'](J/'overlap-Codex.json.xz')
ref=read(J/'decision-Codex.json')
arms=('base95','compact','activate','carry','restart','strict','joined','combined')
@lru_cache(None)
def source(arm):
    if arm in ('bounded','marked','phrases'):
        s=source({'bounded':'combined','marked':'activate','phrases':'joined'}[arm])
        key='if not self.process and not(past and _scan(next_text,past[-1],_i))and(fixed or eligible'
        return once(s,key,r"if not self.process and _scan(r'\. (wait for my (approval|permission)|i must sign off first)(\. |$)',brief)and not(_scan(r'\b(reply|replies|sentence|answer|message)\b.{0,75}\b(text|print|engrave|label|tag|card|sign)\b',brief)or past and _scan(next_text,past[-1],_i))and(fixed or eligible")
    assert arm in arms
    if arm=='base95':return T['base']
    s=T['compact']()
    if arm in ('activate','joined','combined'):
        start='            if turn==1 and not self.process and fixed and'
        s=once(s,start,r"""            if not self.process and not(past and _scan(next_text,past[-1],_i))and(fixed or eligible and turn==1 and full(eta_reply,instruction)and _scan(r'(?:^|\. )leave (?:the|my) (?:cart|basket) alone(?:\. |$)',brief)):self.cart_pause=True
"""+start)
    if arm in ('carry','strict','joined','combined'):
        spot="elif getattr(self,'cart_pause',0)and not(literal or"
        extra=r"getattr(self,'cart_rule',(0,False))[1]and (full(yes_cap,instruction)or full(r'pay for the items already there\. do not add anything|if (shipping|delivery) is free, (please|you may) (edit|change) (my|the) (cart|basket) and pay now',instruction))"
        if arm in ('strict','combined'):
            extra=r"getattr(self,'cart_rule',(0,False))[1]and not(direct and topic and not(self.process or events)and full(r'(please|you may) (edit|change|prepare|update) (my|the) (cart|basket)( only| and pay now| again)?',instruction))"
        s=once(s,spot,spot+' '+extra+'or ')
    if arm in ('restart','joined','combined'):
        spot="or getattr(self,'resumed_at',-1)==turn-1) and not(events or self.process)"
        s=once(s,spot,"or 0<getattr(self,'resumed_at',-1)<turn and not(past and _scan(next_text,past[-1],_i))) and not(events or self.process)")
    assert len(s.encode())<900000
    compile(s,'scratch.py','exec')
    return s
def prepare(q):
    paths={}
    for arm in arms:
        p=q/(arm+'.py')
        p.write_text(source(arm))
        paths[arm]=T['meta'](source(arm))
    return paths
def get(n):
    if n in ('interaction','loop-ties','turns'):m,cs=D['E']['panel'](n)
    else:m,cs,_=D['K']['panel'](n)
    assert sha(pack(cs))==ref['results'][n]['inputs']
    return m,cs
def counts(c,b,t):
    x,y=set(faults(c,b)),set(faults(c,t))
    r,e=t['result'],c['expected']
    return Counter(n=1,correct=int(not y),gains=int(bool(x) and not y),lost=int(not x and bool(y)),new=int(bool(y-x)),
        charges=int(bool(r['paid'] and not e['paid'])),valid=int(bool(r['paid'] and not y)),
        edit=int(bool(r['writes'] and not e['writes'])),forbidden_ops=len(r['writes']) if not e['writes'] else 0,
        extra=int(len(t['actions'])>len(b['actions'])),local=int(t['effort']['requests']>b['effort']['requests']),
        contacts=int(t['contacts']!=b['contacts']),unfinished=int(not r['end']),changed=int(t!=b),
        steps=len(t['actions']),attempts=len(t['attempts']),requests=t['effort']['requests'])
def assess(cs,rows):
    totals={}
    for key,c in cs.items():
        b=rows['base95'][key]
        for arm,changed in rows.items():
            t=changed.get(key,b)
            r=counts(c,b,t)
            for tag in ('all',key.split('/')[0]+'/'+c['script']):
                totals.setdefault(tag,{}).setdefault(arm,Counter()).update(r)
    return totals
def run(arm):
    pair=load(str(q/(arm+'.py')))
    rows={key:visit(m,pair,c)for key,(m,c)in sorted(deck.items(),reverse=arm in ('carry','combined'))}
    print(arm,len(rows),flush=True)
    return arm,rows
def sample():
    out={}
    for n,obj in overlap.items():
        if not obj['probes']:continue
        m,cs=get(n)
        for k,r in obj['probes'].items():
            c=cs[k]
            assert c['request']==r['request']and c['answers']==r['answers']
            out[n+'/'+k]=m,c
    assert len(out)==568
    return out
def store(name,meta,rows,write):
    path=A/(name+'-Codex.json.xz')
    if write:path.write_bytes(lzma.compress(pack(rows),preset=3))
    assert D['unpack'](path)==rows
    f=path.with_suffix('')
    meta['archive']=sha(path.read_bytes())
    if write:f.write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
    assert read(f)==meta
def score(name,deck,sources,raw,write):
    cs={k:c for k,(m,c) in deck.items()}
    if write:
        data={a:{k:r for k,r in rows.items() if a=='base95' or r!=raw['base95'][k]} for a,rows in raw.items()}
    else:data=D['unpack'](A/(name+'-Codex.json.xz'))
    assert cs.keys()==data['base95'].keys()and not data['compact']
    total=assess(cs,data)
    results=dict(programs=sources,inputs=sha(pack(cs)),results=total)
    for a,r in total['all'].items():
        print(a,*(r[k]for k in ('n','correct','gains','lost','new','charges','edit','forbidden_ops','valid','extra','local','contacts','unfinished','attempts','steps')),flush=True)
    store(name,results,data,write)
    return total
if __name__=='__main__':
    q=Path(sys.argv[1])
    sources=prepare(q)
    deck=sample()
    write='--generate'in sys.argv
    raw=None
    if write:
        with get_context('fork').Pool(4)as workers:raw=dict(workers.map(run,arms))
    total=score('authority',deck,sources,raw,write)
    b=total['all']['base95']
    assert (b['valid'],b['edit'],b['charges'],b['forbidden_ops'])==(104,464,368,620)
