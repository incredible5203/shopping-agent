"""Disposable single-owner offer intervention. No writes or agent imports."""
PIN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
SEND="                batch = self.send([(n,key,text)],self.tail()-1)"
SELECT="                need = key + ': ' + hits[0]"
GUARD=r""" and hits[0] in values[:4] and (
                        ordinal or re.fullmatch(r'[\w-]+',hits[0]) and not re.fullmatch(
                            r'yes|ok(?:ay)?|pay|buy|order|checkout|proceed|approved?|confirm|submit|go|authorize',hits[0],re.I)
                        and re.fullmatch(r'(?:i (?:prefer|like|want) )?'+re.escape(hits[0])+r'(?:,? please)?[.! ]*',answer.strip(),re.I))"""


def once(text,before,after):
    assert text.count(before)==1
    return text.replace(before,after)


def inject(text,guard):
    text=once(text,SEND,"                prior_scope = self.mandate\n"+SEND)
    return once(text,SELECT,"""                if not earlier and prior_scope in ('hold','stop') and self.mandate==''"""+guard+""":
                    self.mandate = prior_scope
"""+SELECT)


def trial(text):
    return inject(text,GUARD)


def broad(text):
    return inject(text,"")


def bare(text):
    anchor="                elif limit=='wait' or not re.fullmatch(r'(?:the )?"
    return once(text,anchor,r"""                elif limit in ('hold','stop') and re.fullmatch(r'i (?:prefer|like|want) [\w-]+',w):
                    pass
"""+anchor)
