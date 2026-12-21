"""Insert a narrow, immediately adjacent buyer revision signal in a disposable source."""
ANCHOR='            if self.cart_lines:\n                self.note_exclusions(words)'
def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def patch(s):
    branch=r"""            if direct and topic and not(self.process or events)and active:
                if turn==1 and limit=='hold'and instruction in('please pay now','you may pay now','i approve')and self.request_scope(True)=='hold':self.recheck=active
                if turn==2 and not limit and active==getattr(self,'recheck',0)and any(full(r'(?:please )?use the [\w-]+ '+re.escape(i.name.lower())+r' instead(?:\. | and )(?:wait for my approval|get my permission first)',instruction)for i in self.items):
                    self.mandate,self.pay_term='hold',active
                    self.delivery_turn,self.delivery_term=turn,active
"""
    assert '.recheck='not in s
    return once(s,ANCHOR,branch+ANCHOR)
