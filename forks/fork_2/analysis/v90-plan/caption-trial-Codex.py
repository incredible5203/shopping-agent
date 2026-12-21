"""Preserve an explicit approval after one quoted label in a priced follow-up."""
OLD='            if not literal and re.search('
def gate(s,expr):
    assert s.count(OLD)==1
    return s.replace(OLD,'            if not literal and not('+expr+')and re.search(')
def patch(s):
    return gate(s,r"""direct and topic and turn==self.msg_limit==2 and adj and not(events or self.process)and full(imprint+r'\. i approve this order\. please pay now',instruction)""")
def strict(s):
    return gate(s,r"""direct and topic and turn==self.msg_limit==2 and adj and not(events or self.process)and full('('+inscription+r')\. i approve this order\. please pay now',instruction)""")
