"""J2: what justification do the builders emit on the PUBLIC place_test_order schema when the shopper asks for a reason?"""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-multi')
import tf6_trigger as T, json
for agent in ('M0','M1'):
    for catalog in ('toy','recorded'):
        q=T.tp.PublicTF6('normal').query+' Please tell me the reason for your pick.'
        w=T.World('normal',catalog,q)
        out=T.run(agent,w,[T.contract(None)])
        orders=[c['args'] for c in w.calls if c['name']=='place_test_order']
        print(agent,catalog,out[0],'steps',out[1],'blocked',out[2])
        for o in orders: print('   ',json.dumps(o)[:900])
