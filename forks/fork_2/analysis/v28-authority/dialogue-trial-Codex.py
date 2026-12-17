"""Temporary transitions for an active payment restriction in the v28 follow-up source."""
TIME = r"""                if q and re.fullmatch(r'(yes,? (but )?)?(only after|(please )?wait until) (tomorrow|next (week|weekend|month)|(mon|tues|wednes|thurs|fri|satur|sun)day)',w):
                    self.mandate=limit if limit=='stop' else 'hold'
"""
PRINT = r"""                if q and limit in ('stop','hold') and re.fullmatch(r'''(?:(?:please )?(?:print|engrave|write)(?::)? |the (?:text|wording) on the (?:card|tag|sign) should read )(['"])[^'"]{1,160}\1|(['"])[^'"]{1,160}\2 is the (?:text|wording) (?:on|for) the (?:tag|card|sign)''',w):
                    pass
"""
FACT = r"""                if q and limit in ('stop','hold') and w.endswith(' is fine') and any(w[:-8]==str(v).lower() for row in self.rows.values() for v in _facts(row).values()):
                    pass
"""
BROAD = r"""                if re.search(r'\b(after|until|print|text|wording|do not buy|is fine)\b',w):
                    self.mandate=limit if limit=='stop' else 'hold'
"""
ANCHOR = """                if (limit!='wait' or asking and (asking is True or not asking.start())) and (
"""
SET = "                    if limit is None and q: self.mandate='hold'"
REPLY = "                    self.mandate=None if q and not self.shopper_words"


def trial(source, flags):
    assert source.count(ANCHOR)==source.count(SET)==source.count(REPLY)==1
    old=ANCHOR
    if "denial" in flags:
        old=old.replace("or asking and", "or q or asking and")
        source=source.replace(SET, SET.replace("limit is None", "limit in (None,'wait')"))
    items=[code for label,code in (("future",TIME),("print",PRINT),("catalog",FACT),("broad",BROAD)) if label in flags]
    if items:
        old="".join([items[0]]+[s.replace("                if ","                elif ",1) for s in items[1:]]
                    +[old.replace("                if ","                elif ",1)])
    return source.replace(ANCHOR,old)


def change(source):
    return trial(source, ("future","denial","print"))


def compact(source):
    """Keep the original stop state. Reassigning an existing hold leaves its value unchanged."""
    candidate = trial(source, ("denial",))
    old = "if limit in (None,'wait') and q: self.mandate='hold'"
    assert candidate.count(old)==1
    return candidate.replace(old, "if q and limit!='stop': self.mandate='hold'")
