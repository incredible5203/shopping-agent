"""Experimental equivalents of a validated ceiling for the two v87 restrictions only."""
def one(s,target,value):
    assert s.count(target)==1,target
    return s.replace(target,value)
def scoped(s,places=('delivery','edit')):
    s=one(s,'def request_scope(self):','def request_scope(self,priced=False):')
    head="            if re.fullmatch(r'(disregard|forget|cancel|abort|stop) "
    s=one(s,head,"            if priced and getattr(self,'price_hold',0)and s.startswith('do not pay if '):s=s.replace('pay','check out',1)\n"+head)
    for k in places:
        end={'edit':':self.cart_pause=True','delivery':':self.delivery_turn,self.delivery_term=turn,'}[k]
        s=one(s,"self.request_scope()=='hold'"+end,"self.request_scope(True)=='hold'"+end)
    return s
def broad(s):
    return one(s,"r'do not check out if the (cost|total) exceeds [0-9]{1,9} us cents'","r'do not (check out|pay) if the (cost|total) exceeds [0-9]{1,9} us cents'")
