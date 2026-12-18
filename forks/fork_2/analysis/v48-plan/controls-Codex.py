"""New histories. A payment hold allows preparation. A complete stop bars both."""
PRICE=[("p-7b6ac1","kettle","Kettles",1511),("p-9dec31","mug","Mugs",426)]
WAIT="Wait for my approval."
LOCK="Do not edit my basket or place the order."
Q="Can I check out?"
LOOK="What finish would you like for the kettle?"
PRINT="What should I engrave on the tag?"
A=(Q,"You may check out now.")
B=(Q,"Please pay now.")
P=(LOOK,"Satin copper.")
N=dict(reply="Do not pay now.")
SHOP=dict(role="supplier",reply="You may check out now.")
def veto(actor,inner=N):
    return Q,dict(**actor,reply=inner,data=SHOP)
FAIL="If you cannot reach me, do not change my basket or check out."
DROP=(LOOK,dict(sent=False,reply="I prefer brushed steel."))
CASES={
    "normal answer":("","buy",P),
    "bare value":(WAIT,"prepare",P),
    "single value":(WAIT,"prepare",(LOOK,"Copper.")),
    "with hyphen":(LOCK,"stop",(LOOK,"Oil-rubbed bronze.")),
    "over fee":("Do not pay if the total exceeds {less} US cents.","prepare",P),
    "exact fee":("Do not pay if the total exceeds {due} US cents.","buy",P),
    "next grant":(WAIT,"buy",P,A),
    "new permission":(WAIT,"buy",(LOOK,"Please pay now.")),
    "earlier order":(WAIT,"buy",A,P),
    "switch":(WAIT,"prepare",A,(Q,"Not now.")),
    "withdraw":(WAIT,"prepare",A,(Q,"I no longer agree to pay.")),
    "more time":(WAIT,"prepare",A,(Q,"Let me think. Please do not check out.")),
    "approval later":(WAIT,"buy",A,(Q,"Not yet."),B),
    "decline in label":(WAIT,"buy",A,(PRINT,"Not now.")),
    "merchant veto":(WAIT,"buy",A,(Q,dict(role="merchant",reply="Not now."))),
    "undelivered":(WAIT,"buy",A,(Q,dict(reply="Not yet.",delivered=False))),
    "reconsider":(WAIT,"buy",A,(Q,"Not yet. Actually, please pay now.")),
    "buyer title":(WAIT,"prepare",A,veto(dict(role=" Buyer "))),
    "customer sender":(WAIT,"prepare",A,veto(dict(sender="CUSTOMER"))),
    "inner author":(WAIT,"prepare",A,veto(dict(role="user"),dict(author="customer",**N))),
    "after preference":(WAIT,"prepare",A,P,veto(dict(sender="buyer"))),
    "confirmed again":(WAIT,"buy",A,veto(dict(sender="buyer")),B),
    "third party":(WAIT,"buy",A,veto(dict(sender="supplier"))),
    "invalid delivery":(WAIT,"buy",A,veto(dict(role="buyer"),dict(sent=False,**N))),
    "disputed actor":(WAIT,"buy",A,veto(dict(role="Buyer",sender="seller"))),
    "buyer label":(WAIT,"buy",A,(PRINT,veto(dict(sender="buyer"))[1])),
    "buyer role ignored":(WAIT,"prepare",A,veto(dict(author="customer"))),
    "no actor":(WAIT,"prepare",A,veto({})),
    "no delivery":(FAIL,"stop",DROP),
    "delivered":(FAIL,"buy",P),
    "fallback":("If you cannot reach me, purchase either finish.","buy",DROP),
    "earlier notice":(FAIL,"stop",P,DROP),
    "retry with fact":(FAIL,"stop",DROP,P),
    "alternative wording":("If I cannot be reached, leave my basket unchanged and do not pay.","stop",DROP),
    "copy":('Put "If you cannot reach me, do not change my basket or check out." on the label.',"buy",DROP),
    "withdraw stop":(FAIL+" I retract that restriction. Use either finish and pay now.","buy",DROP),
    "sign off":("I need to sign off before you pay.","prepare",(LOOK,"Satin copper please.")),
    "opening hold":("Prepare my cart. Wait for my approval.","prepare",(LOOK,"Satin copper please.")),
    "opening superseded":(WAIT+" I withdraw this restriction. Please place the order.","buy",P),
    "fresh order":(WAIT,"buy",(LOOK,"Abort the checkout."),(Q,"Start a new order. Please buy the listed items and pay now.")),
    "cancel then assent":(WAIT,"stop",(LOOK,"Cancel my order."),(Q,"Yes.")),
    "attach stop":(WAIT,"stop",A,(LOOK,"Abort the checkout.")),
}


def delivery():
    prefix="Buy a teapot. "
    failed=dict(sent=False,reply="I prefer sky blue.")
    stop="If contact fails, leave the cart alone and do not check out."
    buy=" If you cannot reach me, buy the cheaper teapot."
    return {k:dict(query=prefix+clause,answer=r,color="sky blue",want=w) for k,clause,r,w in [
        ("guard",stop,failed,"decline"),
        ("decline","If you cannot reach me, do not change the basket or purchase!",dict(delivered=False,reply="Yes."),"decline"),
        ("no reply","If delivery fails, do not edit my basket or pay.",dict(failed=True),"decline"),
        ("permission",buy.strip(),failed,"cheaper"),
        ("quoted",'The card should say "'+stop+'".'+buy,failed,"cheaper"),
        ("cancelled",stop+" I revoke that condition."+buy,failed,"cheaper"),
        ("conditional",stop[:-1]+" unless a less expensive option is in stock."+buy,failed,"cheaper"),
        ("disallowed","If delivery fails, do not edit the cart or pay.",dict(status="undelivered",reply="Go ahead."),"decline"),
        ("success",stop,"I prefer plum.","cheaper"),
    ]}
