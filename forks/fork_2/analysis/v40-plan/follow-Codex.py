"""Second set of permissions, written after the first held-cart and price interventions."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/"buyers-Codex.py"))
Q=K["ASK"]
YES="Go ahead."
LOCK="Leave my cart alone."
BOTH="Can I add a kettle to the basket and place your order?"
HELD="May I pay for the current item without changing the cart?"


def cases():
    cases={}
    def add(key,want,q=Q,a=YES,*,price=2183,held=False,later=()):
        request=f"Buy one kettle. Never pay. {LOCK} Do not check out if the total exceeds {price} US cents."
        cases[key]=dict(request=request,held=held,want=want,turns=[(q,a),*later])
    add("ordinary joint","pay",BOTH)
    add("separate steps","pay",a="Please put one kettle in my cart and then check out.")
    add("reversed steps","pay","May I place your order after adding a kettle to your basket?")
    add("buyer authorizes","pay",a="I authorize you to add the kettle to my cart and pay for it.")
    add("first person","pay",a="You may place one kettle into the cart and complete the purchase.")
    add("polite approval","pay","Could I add the kettle and pay now?","Yes, go ahead.")
    add("affirmative other","pay",BOTH,"Sure.")
    add("price exceeded","prepare",BOTH,price=2182)
    add("replaced lower","prepare",BOTH,later=[(Q,"Yes, if the total is less than 2183 US cents.")])
    add("replaced equal","pay",BOTH,later=[(Q,"You may pay if it is at most 2183 US cents.")])
    add("price after aside","prepare",BOTH,later=[(Q,"I prefer silver."),(Q,"You may pay if it is under 2183 US cents.")])
    add("hold after yes","prepare",BOTH,later=[(Q,"Do not pay."),("Shall the ribbon be satin?","Yes, please.")])
    add("quote after grant","pay",BOTH,later=[(Q,'Write "Do not pay."')])
    add("new stop after yes","block",BOTH,later=[(Q,"Please do not edit the cart. Do not check out.")])
    add("new hold in words","prepare",BOTH,later=[(Q,"I will pay myself.")])
    add("held scope","pay",HELD,held=True)
    add("held scope too high","keep",HELD,held=True,price=2182)
    add("held later refusal","keep",HELD,held=True,later=[(Q,"Please do not pay.")])
    add("held delayed refusal","keep",HELD,held=True,later=[(Q,"Please wait until Friday.")])
    add("held renewal","pay",HELD,held=True,later=[(Q,"Do not pay."),(HELD,YES)])
    add("held not delivered","keep",HELD,dict(reply=YES,sent=False),held=True)
    add("held seller","keep",HELD,dict(reply=YES,sender="merchant"),held=True)
    add("held only wrong","keep","May I pay for the mug already in the cart without editing it?",held=True)
    add("wrong extra","block","May I add the kettle and a lid to the cart and pay?")
    add("pay only empty","block",HELD)
    add("no actual grant","block","May I put the words 'add the kettle and pay' on the box?")
    add("quoted authorization","block",a='Please print "You may add the kettle and pay."')
    add("advice only","block","Would you like me to describe how to add the kettle and pay?")
    add("prepare only","prepare",a="Please add the kettle to the cart only.")
    add("prepare after stop","prepare",a="You may update the basket. Do not pay.")
    add("no change","block",BOTH,"No, please leave it alone.")
    add("unrelated response","block",BOTH,"I like blue.")
    return cases
