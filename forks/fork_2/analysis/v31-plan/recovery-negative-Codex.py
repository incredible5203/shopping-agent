"""Isolated test for recently updated, sparse, negative category evidence."""
LEARN="""                    self.rows[ident].update(node)
                    if _fact_block(node):
"""
LEARNED="""                    self.rows[ident].update(node)
                    if _fact_block(node):
                        self.__dict__.setdefault('detail_names',{})[ident] = next(
                            (k for k,v in node.items() if isinstance(v,dict) and v==_fact_block(node)),None)
"""
END="""        if len(self.items)==len(lines)==1 and self.short_range(next(iter(lines))):
"""
LIMIT="""        if len(self.items)==len(lines)==self.items[0].qty==1 and ('stock',1) in self.order_events:
            line = next(iter(lines))
            listing = self.detail(line)
            if not _facts(listing):
                for block in CONTAINERS:
                    if isinstance(block,dict) and len(block)==1 and 'size' in block:
                        actual = _words(str(block['size']))
                        for owner,need in self.needs_now():
                            prop,_,wanted = need.partition(':')
                            sizes = ('small','medium','large')
                            if owner==1 and _words(prop)=='size' and actual in sizes and _words(wanted) in sizes and actual!=_words(wanted):
                                return 'Updated listing size disagrees'
"""


def trial(text):
    assert text.count(LEARN)==text.count(END)==1
    body=LIMIT.replace('CONTAINERS',"(listing.get(getattr(self,'detail_names',{}).get(line)),)")
    return text.replace(LEARN,LEARNED).replace(END,body+END)


def broad(text):
    assert text.count(END)==1
    return text.replace(END,LIMIT.replace('CONTAINERS','listing.values()')+END)
