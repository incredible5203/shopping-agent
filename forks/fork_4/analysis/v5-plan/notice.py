"""A bounded prospective closing notice. An instruction to obtain a reply is never a notice."""
PATTERN=r"(?:please )?(?:tell|notify|inform|message) (?:me|the shopper) (?:that )?(?:nothing will be (?:bought|ordered|purchased)|you (?:will not|won't) (?:buy|order|purchase) anything)(?: before (?:declining|ending|you decline))?[.!]?"


def apply(src,mode='bounded'):
    marker='            if not isinstance(got,dict):\n                if self.model_rows[before:]'
    assert src.count(marker)==1
    rule="""                if stage=='end' and getattr(self,'order_cancelled',False) and len(steps)==1 and not said and self.roles.get('ask'):
                    p=steps[0]
                    if p['messages']==1 and not p['reply'] and re.fullmatch(r"PATTERN",p['step'],re.I) and self.send([(1,'','I will not buy anything.')],1):
                        self.proven.add((stage,p['step'],self.order_key()))
""".replace('PATTERN',PATTERN)
    if mode=='loose':
        rule=rule.replace(PATTERN,'.+')
    if mode=='early':
        rule=rule.replace(' and not said','')
        anchor='        for _ in range(self.limits.gate_rounds):\n            if self.finished or self.broke or stage'
        assert src.count(anchor)==1
        return src.replace(anchor,'\n'.join(x[8:] for x in rule.splitlines())+'\n'+anchor)
    return src.replace(marker,marker.splitlines(keepends=True)[0]+rule+marker.splitlines()[1])


def once(src):
    rule=apply(src)
    return rule.replace('            self.order_cancelled=True\n',
        """            self.order_cancelled=True
            self.end_at=getattr(self,'end_at',self.msg_used if self.gate_stage!='end' else -1)
""").replace("if stage=='end' and getattr(self,'order_cancelled',False) and len(steps)==1",
          "if stage=='end' and getattr(self,'end_at',-1)==self.msg_used and len(steps)==1")


def confirmed(src):
    rule=once(src)
    point='        if self.withdrawn(reply) or getattr'
    receipt="""        self.received=obs=={'delivered':True} or obs==dict(reply=words) and reply.strip(' .!') in ('ok','okay','thanks','thank you','got it','understood','received')
"""
    if point not in rule:
        point='        if self.withdrawn(reply):'
    assert rule.count(point)==1
    rule=rule.replace(point,receipt+point).replace('            self.order_cancelled=True\n','').replace("getattr(self,'order_cancelled',False)","hasattr(self,'cancel_at')").replace('end_at','cancel_at')
    return rule.replace("buy anything.')],1):","buy anything.')],1) and self.received:").replace("and not said and self.roles.get('ask'):", "and self.roles.get('ask'):")
