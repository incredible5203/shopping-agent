"""Disposable v4 approval trials. Importing performs no reads or writes."""

PIN = 'f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7'
FROZEN = '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'


def apply(source: str, arms: str) -> str:
    anchor = '        if re.search(r"\\b(?:no|not|never|unless|if|but|except|only|wait|instead|'
    assert source.count(anchor)==1
    if arms == 'X':
        # Negative control. A valid number does not grant checkout permission.
        return source.replace(anchor, "        if self.quote_matches(reply,True):return True\n"+anchor)
    if not arms:
        return source
    assert set(arms) <= {'A','B','L','S','T','M','F','H'} and set(arms)&{'A','B'}
    assert len(set(arms)&set('MST'))<=1 and not ('H' in arms and 'F' in arms)
    branches = []
    if 'A' in arms:
        branches.append("r'i authori[sz]e payment of '+amt+' for (?:one|1) '+re.escape(self.items[0].name.lower())")
    if 'B' in arms:
        branches.append("r'(?:yes,? )?(?:please )?place (?:the|this) order if the total is exactly '+amt")
    insert = r"""        if 1==len(self.items)==len(self.cart_lines)==self.items[0].qty:
            i,n=next(iter(self.cart_lines.items()))
            amt=r'(\d{1,9}(?:\.\d{1,2})?) ([a-z]{3})'
            m=re.fullmatch(PATTERN,r)
            if m and n==1 and self.quote_matches(question,True):
                v,u=filter(None,m.groups())
                return float(v)==self.cart_total() and self.rows.get(i,{}).get('currency')==u.upper()
""".replace('PATTERN', "+'|'+".join(branches))
    if 'L' in arms:
        insert=insert.replace('if 1==len(self.items)', 'if self.msg_used==self.msg_limit and 1==len(self.items)')
    if 'F' in arms:
        assert 'L' in arms
        insert=insert.replace('self.msg_limit and 1==', 'self.msg_limit==1==')
    if 'H' in arms:
        insert=insert.replace('if m and n==1 and', "if m and n==1 and self.approval_due() and not any(t[3]==self.roles.get('buy') for t in self.step_rows) and")
    if 'M' in arms:
        insert=insert.replace("==u.upper()", "==(self.money or u.upper())==u.upper()")
    if 'S' in arms or 'T' in arms:
        insert=insert.replace('return float(v)', 'self._once=float(v)').replace('==u.upper()', "==(self.money or u.upper())==u.upper()\n                return self._once")
        if 'T' in arms:
            anchor2 = "                return self.blocked('required step pending')"
            consume = "\n            if order and getattr(self,'_once',False):self.consent=''"
        else:
            anchor2 = '        self.env.safe_read = name in reads'
            consume = "\n        if getattr(self,'_once',False):self._once,self.consent=False,''"
        assert source.count(anchor2)==1
        source=source.replace(anchor2,anchor2+consume)
    return source.replace(anchor,insert+anchor)


def transform(source: str) -> str:
    return apply(source, 'ABLSH')

def single_reply(source: str) -> str:
    """Never infer new authority when a reply carries a second event or interpretation."""
    out=transform(source)
    for old,new in [('def grants(self,reply,question):','def grants(self,reply,question,plain=False):'),
                    ('self.grants(words,text)','self.grants(words,text,obs==dict(reply=words))'),
                    ('if self.msg_used==self.msg_limit and 1==','if plain and self.msg_used==self.msg_limit and 1==')]:
        assert out.count(old)==1
        out=out.replace(old,new)
    return out


def paired(source):
    """J binds new authority to an unambiguous single-item question and the displayed title."""
    out=single_reply(source)
    for old,new in [
        ("            m=re.fullmatch(r'i authori",r"""            item=self.items[0]
            title=self.rows.get(i,{}).get('title')
            q=re.fullmatch(r'(?:may|can|should) i (?:place (?:this|the) order for|buy|order) (?:one|1) '+re.escape(item.name.lower())+r' (?:at|for) '+amt+r'\?',question.lower().strip())
            m=re.fullmatch(r'i authori"""),
        ('if m and n==1 and self.approval_due()',"""if q and m and n==1 and isinstance(title,str) and title.lower()==item.name.lower() and not (self.options.get(i) or item.musts or item.told) and self.approval_due()"""),
        ('self._once=float(v)==self.cart_total()', 'self._once=u==q[2] and float(v)==float(q[1])==self.cart_total()')]:
        assert out.count(old)==1
        out=out.replace(old,new)
    return out
