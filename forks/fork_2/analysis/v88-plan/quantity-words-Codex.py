"""One disposable pricing candidate and a challenge that expands all four readers."""
TABLE="6:'six',7:'seven',8:'eight',9:'nine',10:'ten'"
def one(s,target,value):
    assert s.count(target)==1,target
    return s.replace(target,value)
def expanded(s):
    mark="4:'four',5:'five'}"
    return one(s,mark,mark[:-1]+','+TABLE+'}')
def priced(s):
    key="4:'four',5:'five'}"
    s=one(s,'def order_pattern(self):','def order_pattern(self,priced=False):')
    s=one(s,key,key+"\n        if priced:counts.update({"+TABLE+"})")
    s=one(s,'goods=Runtime.order_pattern(self)\n            if goods and all','goods=Runtime.order_pattern(self,not brief.get(\'process\'))\n            if goods and all')
    return one(s,'goods=Runtime.order_pattern(self)\n                if not goods','goods=Runtime.order_pattern(self,getattr(self,\'price_hold\',0))\n                if not goods')
