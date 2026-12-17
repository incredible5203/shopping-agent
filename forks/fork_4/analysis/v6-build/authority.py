"""Limit the new role exception to a current, explicit order cancellation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v6-plan'))
import experiments as exp


def qualify(src, mixed=False):
    # Reuse the secondary cancellation grammar, without changing its stop decision.
    anchor="        if answer is not None and any(k.lower() in ('reply','answer','response')"
    line,=[s for s in src.splitlines() if s.startswith(anchor)]
    pattern=line.partition('re.fullmatch(')[2].partition(',v.strip()')[0]
    assert pattern.startswith('r"') and pattern.endswith('"')
    src=exp.once(src,line,'        cancel_text='+pattern+'\n'+line.replace(pattern,'cancel_text'))
    mark='            self.cancel_at=getattr(self,'
    line,=[s for s in src.splitlines() if s.startswith(mark)]
    rule="obs in (dict(reply=words),dict(answer=words),dict(response=words)) and re.fullmatch(cancel_text,reply)"
    if mixed:
        rule="("+rule+" or len(obs)==2 and getattr(self,'cancel_at',-1)==self.msg_used and re.fullmatch(r\"yes[.!]?|(yes,? )?(please )?place (my|the|this) order[.!]?\",reply))"
    proof="        if answer is not None and "+rule+" and self.order_question(text):\n            self.explicit_stop=self.msg_used,self.order_key()"
    src=exp.once(src,line,line+'\n'+proof)
    return exp.once(src,"(self.cancelled or hasattr(self,'cancel_at')) and not any(",
        "(self.cancelled or hasattr(self,'cancel_at')) and getattr(self,'explicit_stop',None)==(self.msg_used,self.order_key()) and not any(")


def quoted(src):
    src=qualify(src)
    # Share the text matcher from the existing one-item approval contract.
    original,=[s for s in src.splitlines() if s.startswith('            q=re.fullmatch(') and 'item.name.lower()' in s]
    amount,=[s.strip()[4:] for s in src.splitlines() if s.startswith("            amt=r'(") and "{1,9}" in s]
    helper="    def unit_question(self,question,item):\n        return "+original.strip()[2:].replace('+amt+','+'+amount+'+')+'\n\n'
    anchor='    def grants(self,reply,question,plain=False):'
    src=exp.once(src,anchor,helper+anchor)
    src=exp.once(src,original,'            q=self.unit_question(question,item)')
    return exp.once(src," and self.order_question(text):\n            self.explicit_stop=self.msg_used,self.order_key()",
        """ and self.order_question(text) and 1==len(self.items)==len(self.cart_lines)==self.items[0].qty:
            sku,n=next(iter(self.cart_lines.items()))
            item=self.items[0]
            title=self.rows.get(sku,{}).get('title')
            if n==1 and isinstance(title,str) and title.lower()==item.name.lower() and self.unit_question(text,item) and self.quote_matches(text,True):
                self.explicit_stop=self.msg_used,self.order_key()""")


if __name__=='__main__':
    from hashlib import sha256
    for name in ('Fq','Fq2','Fu'):
        raw=(quoted(exp.trial('Fs')) if name=='Fu' else qualify(exp.trial('Fs'),name=='Fq2')).encode()
        assert len(raw)<900000
        print(name,len(raw),sha256(raw).hexdigest())
        (Path(sys.argv[1])/(name+'.py')).write_bytes(raw)
