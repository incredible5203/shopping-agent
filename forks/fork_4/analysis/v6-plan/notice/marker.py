"""Refine trial t with a proof specific to one verified fallback notice."""
GRANT="self.proven.add((stage,p['step'],self.order_key()))"
GUARD="not any(p['when']=='end' for p in self.process) or self.msg_used==getattr(self,'cancel_at',-2)+1 and self.received"
MARK="self.end_proof=self.msg_used,self.order_key(),[p['step']]"
CHECK="not (ends:=[p['step'] for p in self.process if p['when']=='end']) or getattr(self,'end_proof',None)==(self.msg_used,self.order_key(),ends)"


def change(src):
    """Apply after t, including when composing t with the notice and receipt variants."""
    assert src.count(GRANT)==src.count(GUARD)==1
    return src.replace(GRANT,GRANT+'\n                        '+MARK).replace(GUARD,CHECK)
