"""Causal cutoff on published interaction data. No archived implementation is loaded."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dispatch43 import *
import field41 as field

def build():
    baseline=iter(list(csv.DictReader((E/'public.csv').open())))
    mods={a:rel.ex.load(trial(a)) for a in ('B','Q','TRV','TRVJ','N')}
    block=mods['B']._fact_block
    result=[]
    for n in (57,58,59):
        for pos,ep in enumerate(field.prior.feed(n)):
            details=[]
            seen=set()
            for e in ep['interaction']:
                text=(e.get('shopper_message') or '').strip()
                if text:
                    src=next(baseline)
                    assert src['digest']==sha(text.encode())[:20] and int(src['race'])==n and int(src['episode'])==pos and int(src['step'])==e['step_index']
                    form,topics=field.prior.form(e['message'])
                    assert form==src['form']
                    if form in ('plain','listed') and len(topics) in (1,2):
                        for topic in topics:
                            exact={v for _,d in details for k,v in d.items() if k==topic and isinstance(v,str)}
                            nearby={str(v) for _,d in details for k,v in d.items() if re.sub(r'[_ -]+',' ',k.lower())==topic}
                            def contains(v):return bool(v.strip() and re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',text,re.I))
                            match=[v for v in exact if contains(v)]
                            before=[d for d,_ in details]
                            # Supply favorable assumptions: one item, an explicit permitted request, clean carrier,
                            # an empty interpretation, two contacts, and an eligible split on a prior turn.
                            q=re.fullmatch(r'What [^?]+? would you like for the (.+)\?',e['message'].strip(),re.I)
                            assert q
                            active={}
                            keys=list(topics) if len(topics)==2 else [topic,'other topic']
                            for arm,mod in mods.items():
                                row=exchange(mod,keys,topic,text,before,phase='retry' if form=='plain' else 'initial',name=q[1])
                                active[arm]=int(bool(row['active']))
                            result.append(dict(race=n,world=src['world'],episode=pos,step=e['step_index'],digest=src['digest'],
                                form=form,after=int(src['after']),category=src['category'],ordinal=topics.index(topic)+1,
                                topic=topic,details=len(details),distinct=len(exact),nearby=len(nearby),literal=sum(contains(v) for v in nearby),
                                matched=len(match),echo=int(contains(topic)),**active))
                # Exclude every observation made in or after the turn being classified.
                for c in e.get('calls') or []:
                    record=c.get('observation')
                    if not isinstance(record,dict):continue
                    facts=block(record)
                    if not facts:continue
                    sig=json.dumps(facts,sort_keys=True)
                    if sig in seen:continue
                    seen.add(sig)
                    details.append((record,facts))
    assert next(baseline,None) is None
    return result

def summarize(data):
    out=[]
    for label in ('after','all plain','two fields'):
        for category in ('all','disclosure','confused','indifferent','ack','one_at_a_time'):
            rr=[r for r in data if (category=='all' or r['category']==category) and
                (int(r['after']) if label=='after' else r['form']==('plain' if label=='all plain' else 'listed'))]
            if not rr:continue
            val=lambda k,n=1:sum(int(r[k])>=n for r in rr)
            out.append(dict(panel=label,category=category,n=len(rr),details=val('details'),exact=val('distinct'),contrast=val('distinct',2),
                   nearby=val('nearby'),literal=val('literal'),matched=val('matched'),ambiguous=val('matched',2),echo=val('echo'),
                   **{a:val(a) for a in ('B','Q','TRV','TRVJ','N')}))
    return out
if __name__=='__main__':
    data=build()
    write('visible.csv',table(data))
    summary=summarize(data)
    write('public.csv',table(summary))
    print([x for x in summary if x['category']=='disclosure'])
