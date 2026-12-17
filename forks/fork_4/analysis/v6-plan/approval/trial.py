"""Private offline source transforms for order authority. Never writes a working agent."""
KEY = "k.lower() in ('reply','answer','response')"
PAIR = ("("+KEY+" or k=='correction' and len(obs)==2 and 'reply' in obs"
        " and self.order_question(text) and re.fullmatch(r'yes[.!]?|(?:yes,? )?(?:please )?place (?:my|this|the) order[.!]?',reply))")
DUE = "if self.consent != key or re.search(TOTAL_STEP,step,re.I) and self.told_key != key:"


def replace(src, token, new):
    assert src.count(token) == 1
    return src.replace(token, new)


def change(src):
    """Consider a narrowly paired shopper correction on a purchase question."""
    return replace(src, KEY, PAIR)


def broad(src):
    """Adverse control. Treat every accompanying string as current shopper evidence."""
    return replace(src, KEY+' and isinstance(v,str)', 'isinstance(v,str)')


def field_only(src):
    """Adverse control. User and transport contexts are not distinguished."""
    return replace(src, KEY, KEY[:-1]+",'correction')")


def count_only(src):
    """Adverse control. Trust the model's estimated number of contacts."""
    return replace(src, DUE, DUE.replace("if self.consent", "if p['messages']>self.msg_used or self.consent"))
