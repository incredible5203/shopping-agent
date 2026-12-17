"""Preserve an explicitly requested free service if a draft omitted its positive choice."""
def apply(s):
    suffix="(?: to my order)?|gift wrap (?:this|the|my) order)"
    assert s.count(suffix)==1
    s=s.replace(suffix,"(?: (?:to|with|for|on) (?:my|this|the) order)?|gift wrap (?:this|the|my) order)")
    phrase="            topic = wrap+r'|wrapping'"
    assert s.count(phrase)==1
    s=s.replace(phrase,r"""            if len(self.items)==1 and self.items[0].name:
                want+=r'|my '+re.escape(_words(self.items[0].name))+r' gift wrapped'
                want='(?:'+want+')'
            topic = wrap+r'|wrapping|gift wrapped'""")
    anchor="""        if value==neutral:
            return neutral
        for line in re.split"""
    assert s.count(anchor)==1
    return s.replace(anchor,r"""        if value==neutral:
            if role!='buy' or reverse or not re.fullmatch(wrap,doc) or not re.search(r'\b(?:options (?:are free|cost nothing)|gift wrapping is free)\b',_words(tool)) or re.search(r'\b(?:except|unless|fee|surcharge|charged|charge|premium)\b',_words(tool)):
                return neutral
            value=True
        for line in re.split""")
