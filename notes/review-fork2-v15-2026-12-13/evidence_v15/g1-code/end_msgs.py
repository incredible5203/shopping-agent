# Races 50-52, train vs sasu_v8: episodes that end without an order, and whether a shopper message was sent after the
# last cart write (the window an end-stage step's message would use). Also messages sent after the last cart write in
# ordered episodes, before the checkout (order-stage window). Read-only on the harvest.
import gzip, json, glob, sys, collections, re
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
RACES={'50':('race50-2026-12-11/raw','06b1a93e-1129-7e5d-8000-8f587de472cd'),'51':('race51-2026-12-12/raw','06b1c18e-4993-77b8-8000-9f3b3fb20d6a'),'52':('race52-2026-12-13/raw2','06b1d546-b2a6-7e6d-8000-5092ead76fef')}
SASU='06b18422-cab0-7988-8000-c61201e76116'
CART=re.compile(r'cart|basket|trolley|hold|stash|add|put|remove|take_from|set_', re.I)
ENDT=re.compile(r'checkout|order|wrap|finish|submit|purchase|settle|decline|pass|end|give_up|no_order|commit', re.I)
for r,(p,train) in RACES.items():
    root=H+p
    eids={}
    for agent in (train,SASU):
        for f in glob.glob(f'{root}/race/*/{agent}/problems.json.gz'):
            d=json.load(gzip.open(f)); b=d.get('body',d)
            for res in b.get('generated_results') or []:
                for it in ((res.get('items') or {}).get('items') or []):
                    if it.get('episode_result_id'): eids[it['episode_result_id']]=('train' if agent==train else 'sasu', it.get('family'))
    c=collections.Counter(); ex=collections.defaultdict(list)
    for eid,(who,fam) in eids.items():
        fp=f'{root}/feedback/{eid[:2]}/{eid}.json.gz'
        try: b=json.load(gzip.open(fp))['body']
        except Exception: c[(who,'no feedback')]+=1; continue
        steps=b.get('interaction') or []
        msgs=[i for i,s in enumerate(steps) if s.get('message')]
        names=[[cl.get('tool_name') or '' for cl in (s.get('calls') or [])] for s in steps]
        cartw=[i for i,ns in enumerate(names) if any(CART.search(n) and not re.search(r'search|find|view|show|look|detail|get|list|browse|narrow|filter|page|item_info|open', n, re.I) for n in ns)]
        last_cart=max(cartw) if cartw else -1
        ordered=b.get('termination_code')=='placed_order'
        after=[i for i in msgs if i>last_cart]
        c[(who,'episodes')]+=1
        k='ordered' if ordered else 'no order'
        c[(who,k)]+=1
        if after:
            c[(who,k+': msg after last cart write')]+=1
            if len(ex[(who,k)])<4: ex[(who,k)].append((b.get('task_id'),fam,steps[after[-1]].get('message')[:110]))
    print(f'race {r}:', {f'{a}|{b}':v for (a,b),v in sorted(c.items())})
    for k,v in ex.items():
        for e in v: print('    ',k,e)
