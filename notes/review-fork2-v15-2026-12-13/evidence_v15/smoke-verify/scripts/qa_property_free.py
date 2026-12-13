import sys; sys.dont_write_bytecode=True
sys.path[:0]=['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw, collections
st=rw.Store.get()
tot=collections.Counter(); ex=collections.Counter()
for tid,t in st.tasks.items():
    needs=t.get('hidden_needs') or []
    if not needs: continue
    for row in t.get('shopper',{}).get('qa',[]):
        n=row.get('n',1); q=row['q']; lp=rw.listed_properties(q)
        rev=any(rw.SubjectShopper._is_reveal(row['a'], nd) for nd in needs)
        names_need=any(rw.SubjectShopper._names(x, nd)!='none' for x in lp for nd in needs) if lp else False
        mentions=any(any(w in rw.words(q) for w in rw._subject_words(nd['field'])) for nd in needs)
        cls='no_list' if not lp else ('lists_need' if names_need else 'lists_other')
        tot[(cls,'asked')]+=n; tot[(cls,'revealed')]+=n*rev
        if cls=='no_list':
            tot[('no_list_mentions_need_word','asked')]+=n*mentions; tot[('no_list_mentions_need_word','revealed')]+=n*(rev and mentions)
            if rev and len(ex)<12: ex[(tid, q[:120], row['a'][:80])]+=n
for k in ['no_list','no_list_mentions_need_word','lists_need','lists_other']:
    a,r=tot[(k,'asked')],tot[(k,'revealed')]; print(k,'asked',a,'revealed',r,'rate %.3f'%(r/a if a else 0))
for k,v in ex.items(): print(v,k)
# cola task specifically
t=st.tasks['t-6fd2a792df']; need=t['hidden_needs'][0]
c=collections.Counter()
for row in t['shopper']['qa']:
    lp=rw.listed_properties(row['q']); n=row.get('n',1); rev=rw.SubjectShopper._is_reveal(row['a'],need)
    if not lp: c['asked']+=n; c['revealed']+=n*rev
    if not lp and rev: print('cola no-list reveal:', n, row['q'][:150])
print('cola no-list', dict(c))
