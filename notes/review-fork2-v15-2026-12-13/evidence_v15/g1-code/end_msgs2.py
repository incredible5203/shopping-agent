# Races 50-52: in episodes with no order, messages among the last 4 steps that are not interview property questions
# ("What ... would you like"), train vs sasu_v8. These are the candidates for an end-stage step's message. Read-only.
import gzip, json, glob, sys, collections, re
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
RACES={'50':('race50-2026-12-11/raw','06b1a93e-1129-7e5d-8000-8f587de472cd'),'51':('race51-2026-12-12/raw','06b1c18e-4993-77b8-8000-9f3b3fb20d6a'),'52':('race52-2026-12-13/raw2','06b1d546-b2a6-7e6d-8000-5092ead76fef')}
SASU='06b18422-cab0-7988-8000-c61201e76116'
Q=re.compile(r'^\s*(what|which)\b.*\bwould you like\b', re.I)
for r,(p,train) in RACES.items():
    root=H+p; eids={}
    for agent in (train,SASU):
        for f in glob.glob(f'{root}/race/*/{agent}/problems.json.gz'):
            d=json.load(gzip.open(f)); b=d.get('body',d)
            for res in b.get('generated_results') or []:
                for it in ((res.get('items') or {}).get('items') or []):
                    if it.get('episode_result_id'): eids[it['episode_result_id']]=('train' if agent==train else 'sasu', it.get('family'))
    c=collections.Counter(); rows=[]
    for eid,(who,fam) in eids.items():
        try: b=json.load(gzip.open(f'{root}/feedback/{eid[:2]}/{eid}.json.gz'))['body']
        except Exception: continue
        if b.get('termination_code')=='placed_order': continue
        steps=b.get('interaction') or []
        tail=steps[-4:]
        m=[s.get('message') for s in tail if s.get('message') and not Q.search(s.get('message'))]
        c[(who,'no-order episodes')]+=1
        if m:
            c[(who,'non-question message in last 4 steps')]+=1
            rows.append((who,b.get('task_id'),fam,b.get('termination_code'),m[-1][:150]))
    print(f'race {r}:', {f'{a}|{b}':v for (a,b),v in sorted(c.items())})
    for x in rows: print('    ',x)
