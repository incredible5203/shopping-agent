"""Disposable operation-preserving reply trial and detection controls. No file writes."""
PIN="d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"
ANCHOR="                elif (limit!='wait' or q or asking and (asking is True or not asking.start())) and ("
SAME=r"""re.fullmatch(r'(?:no (?:further )?changes(?:,? please)?|(?:my |the )?instructions (?:are |remain )?unchanged|(?:please )?keep (?:my |the )?instructions (?:unchanged|as they are)|nothing has changed)',w)"""


def insert(text, condition, action="pass"):
    assert text.count(ANCHOR)==1
    return text.replace(ANCHOR, "                elif "+condition+":\n                    "+action+"\n"+ANCHOR)


def trial(text):
    return insert(text, "limit in ('hold','stop') and "+SAME)


def unsafe(text):
    return insert(text, "limit in ('hold','stop')")


def imposed(text):
    return insert(text, SAME, "self.mandate='hold'")
