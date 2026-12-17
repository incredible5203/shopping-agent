"""Generate disposable v6 checkout experiments only. The v5 preflight gate stays unchanged."""
READ = """name in reads and o.keys()<={self.id_key,self.stock_key,self.price_key,'title','category','currency'} and any(o.get(self.id_key)==i and o==self.rows.get(i) for i in held)"""
APPROVAL = r"""name==ask and len(o)==1 and isinstance(o.get('reply'),str) and re.fullmatch(r'yes(?:,? (?:please )?(?:place (?:my|this|the) order|proceed|i approve (?:my|this|the) order))?[.!]?',o['reply'].strip(),re.I) and len(self.items)==1 and re.fullmatch(r'(?:may|can|should) i (?:place (?:this|the) order for|buy|order) (?:one|1) '+re.escape(self.items[0].name)+r' (?:at|for) \d+(?:\.\d+)? [a-z]{3}\?',text.strip(),re.I)"""
DENIED = """name==edit and len(o)==1 and o.get('ok') is False"""

def variant(src, arm):
    if arm=='v5':
        return src
    if arm=='model':
        marker='        self.note_named = any((g in self.rows for g in gone))\n'
        assert src.count(marker)==1
        return variant(src,'sticky').replace(marker,marker+
            '        if self.note_sold and not self.note_named:self.stale_order=self.cart_lines.copy()\n')
    if arm=='sticky':
        assert src.count('        self.stale_order = None\n')==2
        return src.replace('        self.stale_order = None\n','',1)
    if arm=='broad':
        conditions=['name in reads or name==ask or name==edit']
    elif arm=='loose':
        conditions=['name in reads and any(o==self.rows.get(i) for i in held)',
                    "name==ask and self.order_question(text) and self.consent==self.order_key()",
                    "name==edit and o.get('ok') is False"]
    else:
        assert arm and set(arm)<=set('RADK')
        conditions=[rule for flag,rule in zip('RAD',(READ,APPROVAL,DENIED)) if flag in arm]
    before='        self.env.safe_read = name in reads\n        self.stale_order = None\n'
    after='        self.step_rows.append([self.env.step, round(at, 1)'
    assert src.count(before)==src.count(after)==1
    src=src.replace(before,before.replace('self.stale_order = None','held,self.stale_order=self.stale_order,None'))
    code="""        if held and data:
            o=data.get('observation')
            if isinstance(o,dict) and (""" + ' or '.join(conditions) + """):
                self.stale_order=held
"""
    if 'K' in arm:
        code=code.replace("if held and data:", "if held and data and not re.search('reserv|allocat|guarant|hold|set aside|restock|binding|lock',self.request+_dump(self.tools),re.I):")
        code=code.replace("place (?:my|this|the) order|proceed|i approve (?:my|this|the) order","(?:place|i approve) (?:my|this|the) order|proceed")
    return src.replace(after,code+after)

def change(src):
    return variant(src,'RADK')
