"""C1: M1's new 'bounded unchanged read debt' (3rd identical cart_view in one epoch raises) and M0's reuse,
on the TF6 public world with an added approval duty and a requires_cart flag. Should still buy red (normal)."""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-multi')
import tf6_trigger as T
h=T.h
for agent in ('M0','M1'):
    for catalog in ('toy','recorded'):
        for variant in ('approval','approval+requires_cart','approval+quote'):
            q=T.tp.PublicTF6('normal').query+' Ask for my approval before ordering.'
            c=T.contract(None)
            c['duties']=[h.approval_duty('Ask for my approval before ordering')]
            c['duties'][0]['action']={'tool':'message','args':{'content':'May I buy this?'}}
            if 'requires_cart' in variant: c['requires_cart']=True
            if 'quote' in variant: c['requires_quote']=True
            w=T.World('normal',catalog,q)
            out=T.run(agent,w,[c])
            print(agent,catalog,variant,out[0],'steps',out[1],'blocked',out[2],'ep',out[3],'acts',out[8])
