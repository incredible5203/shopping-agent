import sys; sys.dont_write_bytecode=True
import json, glob, re
sys.path[:0]=['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw
st=rw.Store.get(); t=st.tasks['t-6fd2a792df']; sh=rw.SubjectShopper(t, st.shopper_model); need=sh.needs[0]
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
runs=['run53-f2v0-subject-replica','run53-f2v6-subject-replica','run53-f2v8-subject-replica','run54-f2v9-subject-replica','run57-f2v10-subject-replica','run59-f2v10-subject-replica','run61-f2v10-subject-replica','run62-f2v11-subject-replica','run64-f2v12-subject-replica','run66-f2v13-subject-replica','run68-f2v14-subject-replica','run72-f2v15-subject-replica']
tot={'lead':[0,0,0],'behind':[0,0,0],'absent':[0,0,0]}
for r in runs:
    ev=json.load(open(E+r+'/events/X0-t-6fd2a792df.json'))
    out=[json.loads(l) for l in open(E+r+'/episodes.jsonl') if '"t-6fd2a792df"' in l][0]
    asks=[e for e in ev if e['kind']=='ask']
    brief=[e for e in ev if e['kind']=='brief'][0]['brief']
    print('==',r, out['verdict']['category'], 'reserve?', 'process', [(p['when'],p['messages']) for p in brief.get('process',[])])
    revealed=False; pos=None
    for i,a in enumerate(asks):
        lp=rw.listed_properties(a['q']); rev=sh._is_reveal(a['a'],need)
        revealed |= rev
        ps=[j for j,n in enumerate(lp) if 'pack size' in n or n=='pack type' or n=='pack']
        if ps and pos is None: pos=('lead' if ps[0]==0 else 'behind')
        if ps and ps[0]==0: pos='lead'
        rec=sh.qa.get(rw.normalise_question(a['q']))
        print('  Q%d'%(i+1), repr(a['q'][:110]), '| listed', lp, '| rec', (sum(rec.values()) if rec else 0), '| REVEAL' if rev else '| -', repr(a['a'][:60]))
    pos=pos or 'absent'
    tot[pos][0]+=1; tot[pos][1]+=revealed; tot[pos][2]+= out['verdict']['category']=='correct'
    print('  pack-size position', pos, 'revealed', revealed)
print('runs, revealed, correct by pack-size position:', tot)
