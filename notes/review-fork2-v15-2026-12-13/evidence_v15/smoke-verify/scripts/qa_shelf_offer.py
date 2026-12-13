import sys, re; sys.dont_write_bytecode=True
sys.path[:0]=['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw, collections
st=rw.Store.get()
SHELF=re.compile(r'\b(on the shelf|the shelf (has|offers|currently)|here (is|are) what|options (on|include|are)|we have|available (are|options)|in stock (are|options)|currently (has|offers|carries))', re.I)
PROP_Q=re.compile(r'^\s*(what|which|do you|for the|would you prefer|any preference|is there)', re.I)
tot=collections.Counter(); ex=[]
for tid,t in st.tasks.items():
    needs=t.get('hidden_needs') or []
    if not needs: continue
    for row in t.get('shopper',{}).get('qa',[]):
        q=row['q']; n=row.get('n',1)
        if not SHELF.search(q): continue
        rev=any(rw.SubjectShopper._is_reveal(row['a'], nd) for nd in needs)
        names=any(any(w in rw.words(q) for w in rw._subject_words(nd['field'])) for nd in needs)
        tot['asked']+=n; tot['revealed']+=n*rev; tot['mentions_need_word']+=n*names; tot['revealed_and_mentions']+=n*(rev and names)
        tot['listed_props_nonempty']+=n*bool(rw.listed_properties(q))
        if rev: ex.append((n, tid, q[:160], row['a'][:70]))
print(dict(tot))
for e in ex[:20]: print(e)
