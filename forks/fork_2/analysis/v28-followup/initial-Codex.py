"""Reversible, whole-clause variations for the initial authority check in v28."""


def splice(source, pairs):
    a=source.index("    def request_scope(self):")
    b=source.index("    def split_ends(",a)
    rule=source[a:b]
    for old,new in pairs:
        assert rule.count(old)==1,old
        rule=rule.replace(old,new)
    return source[:a]+rule+source[b:]


def loose(source):
    return splice(source,[
        ("|stop shopping|","|stop shopping|leave (?:the|my) (?:cart|basket) alone|do not add anything to (?:the|my) (?:cart|basket)|"),
        ("('never mind',","('never mind','just looking',"),
        ("|find|show me)","|find(?: the prices? of)?|browse for|show me)")])


def research(source):
    return splice(source,[
        ("revised = False","revised = no_edit = False"),
        ("            elif (re.fullmatch", """            elif re.fullmatch(r'leave (?:the|my) (?:cart|basket) alone|do not add anything to (?:the|my) (?:cart|basket)',s):
                no_edit = True
            elif (re.fullmatch"""),
        ("|skip checkout|","|just looking|skip checkout|"),
        ("|find|show me)","|find(?: the prices? of)?|browse for|show me)"),
        ("                if re.fullmatch(r'(?:only )?", """                if revised and s.startswith(('buy ','order ','add ','put ','only ')):
                    no_edit = False
                if re.fullmatch(r'(?:only )?"""),
        ("        return scope\n","        return 'stop' if no_edit and scope=='hold' else scope\n")])


def cart(source):
    return splice(source,[
        ("if re.fullmatch(r'(?:only )?","if end:=re.fullmatch(r\"(?:only )?"),
        ("(?:put|add) '+goods+r' ", "(?:put|add) \"+goods+r\" "),
        ("my (?:cart|basket)',s):", "my (?:cart|basket)( only|,? (?:and|but) (?:stop there|(?:do not|don't) (?:pay|check out|buy)))?\",s):"),
        ("s.startswith('only ') and not scope","(end[1] or s.startswith('only ')) and not scope")])


def owner(source):
    return splice(source,[
        ("|i will take care of checkout|","|"),
        ("|handle checkout|","|(?:handle|take care of) (?:payment|checkout)|"),
        ("|only i may authorize payment|","|(?:only i may|i alone will) authorize payment|")])


def change(source: str) -> str:
    return owner(cart(research(source)))


def broad(source):
    start="    def request_scope(self):\n"
    return change(source).replace(start,start+'''        if re.search(r"\\b(?:prices?|browse|research|cancel|just looking)\\b",self.request,re.I):
            return 'stop'
        if re.search(r"\\b(?:pay|checkout|check out|payment|only)\\b",self.request,re.I):
            return 'hold'
''')


def compact(source: str) -> str:
    """Keep the same clauses. Only the cart match reads any capturing group."""
    src=change(source)
    begin=src.index("    def request_scope(self):")
    goods=src.index("                goods = ",begin)
    prefix=src[begin:goods].replace("(?:","(")
    prefix=prefix.replace('elif (re.fullmatch(r"', 'elif re.fullmatch(r"')
    prefix=prefix.replace('",s)\n                    or re.fullmatch(r\'run it','|run it')
    prefix=prefix.replace("if i say yes',s)):",'if i say yes",s):')
    prefix=prefix.replace("if scope!='stop':\n                    scope = 'hold'","if scope!='stop': scope='hold'")
    src=src[:begin]+prefix.replace(" = ","=")+src[goods:]
    return splice(src,[
        ("'only ')):\n                    no_edit = False","'only ')): no_edit=False"),
        ("r'(?:buy|order|find(?: the prices? of)?|browse for|show me) '","'(buy|order|find( the prices? of)?|browse for|show me) '")])
