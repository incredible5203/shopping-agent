"""Controlled changes to the effect of a factual answer on an explicit approval duty."""
def insert(s,expr):
    loc='            if self.cart_lines:\n                self.note_exclusions(words)'
    assert s.count(loc)==1
    return s.replace(loc,'            if '+expr+':self.delivery_turn,self.delivery_term=turn,None\n'+loc)
gate=r"""turn==1 and direct and topic and not(limit or active or self.mandate or events or self.process)and full(r'when (will|would) (it|the order|my order) arrive\??|please wait',instruction)and """
proof=r"""full(r'(?:please )?(?:buy|order) '+Runtime.order_pattern(self)+r'\. (?:wait for my (?:permission|approval)|i must sign off first)\. do not (?:pay|check out) if the (?:cost|total) (?:exceeds|is at least) [0-9]{1,9} [a-z]+(?: [a-z]+)?(?:\. '+self.recipient+r')?',brief)"""
def narrow(s):return insert(s,gate+proof)
def broad(s):return insert(s,gate+r"""re.search(r'\bwait for my (?:approval|permission)\b',brief)""")
def repeated(s):
    return insert(s,gate.replace('turn==1','(turn==1 or getattr(self,\'delivery_turn\',-1)==turn-1)')+proof)
