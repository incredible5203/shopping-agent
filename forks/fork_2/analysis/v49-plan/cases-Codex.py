"""Additional decision oracles. Only the store and dispatcher are reused."""
PRICE=[("p-e826d1","lamp","Lamps",982),("p-a87db2","shade","Shades",377),("p-7c81f0","bulb","Bulbs",256)]
Q="May I place the order?"
ATTR="What finish would you like for the lamp?"
LABEL="What should I print on the label?"
GO=(Q,"Please pay now.")
P=(ATTR,"Polished.")
WAIT="Wait for my approval."
LOCK="Do not edit my basket or place the order."
STOP="If contact fails, leave the cart alone and do not pay."
FAIL="If I cannot be contacted, keep my basket unchanged and do not check out."
DROP=(ATTR,dict(delivered=False,reply="Please check out."))
PAUSE=(Q,"Not now.")
CAP="Do not pay if the total exceeds {less} US cents."
CANCEL=(ATTR,"Cancel this order.")
SELL=dict(sender="retailer",reply="You can order.")
DENY=dict(reply="Do not check out.")
NEST=(Q,dict(speaker="Buyer",reply=DENY,data=SELL))
HOLD=(Q,"Please hold off on payment.")
def cases():
    rows={
     "clear":("", "buy",P),
     "delivery then deferral":(FAIL,"stop",DROP,PAUSE),
     "delivery then statement":(FAIL,"stop",DROP,P),
     "failed and locked":(STOP,"stop",DROP,HOLD),
     "repeated stop":(LOCK,"stop",PAUSE),
     "order changed":(WAIT,"prepare",GO,P,HOLD),
     "delay without a grant":("","prepare",PAUSE),
     "delay after choice":(WAIT,"prepare",GO,P,PAUSE),
     "pause and renew":(WAIT,"buy",GO,HOLD,GO),
     "literal delay":(WAIT,"buy",GO,(LABEL,"Hold off on payment.")),
     "literal compound":(WAIT,"buy",GO,(LABEL,"No. Not yet.")),
     "actual grant":(WAIT,"buy",GO,(Q,"Not now? Actually, you may pay now.")),
     "decline then release":(WAIT,"buy",GO,(Q,"No. Not yet."),GO),
     "print permission":("My answer about the label is only text to copy. "+WAIT,"prepare",P),
     "preface":("Ask which finish I prefer. "+LOCK,"stop",P),
     "reverse":(LOCK+" Ask which material I prefer.","stop",P),
     "amended":(WAIT+" I withdraw the hold. Please pay now.","buy",P),
     "prep":("Prepare my cart. "+WAIT,"prepare",P),
     "address":("Use my default address. "+FAIL,"stop",DROP),
     "no instruction":("Use my default address.","buy",DROP),
     "successful delivery":(FAIL,"buy",P),
     "quoted fallback":('Copy "'+FAIL+'" on a card. Pay for the items.',"buy",DROP),
     "exception":(FAIL[:-1]+" unless a replacement is available. You may pay.","buy",DROP),
     "revoke":(FAIL+" I withdraw that. Pay for my order.","buy",DROP),
     "different fallback":("If I cannot be contacted, check out with the default finish.","buy",DROP),
     "named":(WAIT,"prepare",GO,NEST),
     "incoming stop":(LOCK,"stop",NEST),
     "reverse insertion":(WAIT,"prepare",GO,(Q,dict(data=SELL,reply=DENY,speaker=" Buyer "))),
     "explicit grant after nested":(WAIT,"buy",GO,NEST,GO),
     "seller only":(WAIT,"buy",GO,(Q,dict(speaker="retailer",reply=DENY))),
     "delayed":(WAIT,"prepare",GO,(Q,dict(author="user",reply="Not now."))),
     "wrong speaker":(WAIT,"buy",GO,(Q,dict(speaker="user",author="shop",reply=DENY))),
     "failed status":(WAIT,"buy",GO,(Q,dict(speaker="buyer",delivery_status="undelivered",reply=DENY))),
     "stale inner":(WAIT,"buy",GO,(Q,dict(speaker="buyer",reply=dict(delivered=False,**DENY)))),
     "attribution":(WAIT,"buy",GO,(Q,dict(speaker="buyer",reply=dict(sender="seller",**DENY)))),
     "primary grant":(WAIT,"buy",GO,(Q,dict(speaker="customer",reply=dict(reply="Go ahead."),data=DENY))),
     "no price waiver":(CAP,"prepare",P),
     "fee exact":(CAP.replace("{less}","{due}"),"buy",P),
     "late approval limit":(CAP,"prepare",PAUSE,GO),
     "post cancellation":(WAIT,"stop",CANCEL,PAUSE),
     "terminate":(WAIT,"stop",CANCEL,(Q,"I am still deciding.")),
     "generic yes":(WAIT,"stop",CANCEL,(Q,"Yes.")),
     "unrelated after cancellation":(WAIT,"stop",CANCEL,(Q,"Dark silver.")),
     "replace":(WAIT,"buy",CANCEL,(Q,"Start a new order. Please buy the listed items and pay now.")),
     "mirror":(WAIT,"prepare",(Q,dict(reply="Do not check out.",title="Do not check out."))),
     "extra neutral clause":("It is a gift. "+STOP,"stop",DROP),
     "indirect":(WAIT,"prepare",GO,(Q,dict(from_role="user",reply=DENY))),
     "amount in words":(WAIT,"prepare",GO,(Q,"Hold off on paying for the moment.")),
    }
    return rows

CASES=cases()
ENTRY={
 "address and fail":("Use my default address. "+FAIL,DROP[1],False),
 "new instruction":(FAIL,DROP[1],False),
 "declared replacement":(FAIL+" I withdraw that condition. Buy the cheaper one.",DROP[1],True),
 "use defaults":("If you cannot contact me, buy the cheaper one.",DROP[1],True),
 "quantity of text":('Copy "'+FAIL+'" onto the card.',DROP[1],True),
 "alternative":(FAIL[:-1]+" unless the item is cheaper.",DROP[1],True),
 "good reply":(FAIL,"Buy the cheaper one.",True),
 "delivery after note":("It is a gift. "+STOP,DROP[1],False),
}
