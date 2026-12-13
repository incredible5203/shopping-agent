import sys; sys.dont_write_bytecode=True
sys.path[:0]=['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw, json, collections
st=rw.Store.get()
t=st.tasks['t-6fd2a792df']
print('keys', list(t.keys()))
print('hidden_needs', json.dumps(t.get('hidden_needs'))[:800])
print('rules', json.dumps((t.get('labels') or {}).get('rules'))[:800])
qa=t['shopper']['qa']
print('qa rows', len(qa), 'total n', sum(r.get('n',1) for r in qa))
sh=rw.SubjectShopper(t, st.shopper_model)
need=sh.needs[0]
for q in ["What packaging type or pack size would you like for the cola?","What pack size or storage type would you like for the cola?","What pack size would you like for the cola?"]:
    rec=sh.qa.get(rw.normalise_question(q))
    print(repr(q), 'recorded', None if not rec else (sum(rec.values()), sum(n for a,n in rec.items() if sh._is_reveal(a,need))))
print('decoy votes', {k:dict(v) for k,v in sh.decoy_votes.items()})
print('first rates', {str(k):round(v,3) for k,v in sh.first_rates.items()})
print('block share', sh.block_share)
