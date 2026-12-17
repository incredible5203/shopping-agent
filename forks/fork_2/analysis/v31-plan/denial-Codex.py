"""A new explicit checkout refusal on an initially open order. Disposable trials only."""
ANCHOR = "            instruction=' '.join(words.lower().split()).rstrip('.!')\n            if self.cancelled_order and order_turn"
DENIAL = r"""re.fullmatch(r"(?:no[,.!] |please )?(?:do not|don['’]t|never) (?:pay|buy|check out|place the order)( now)?",instruction)"""
SCOPE = r"""len(self.items)==1 and self.items[0].qty==1 and re.fullmatch(
                    r'(?:please )?(?:buy|order) (?:one|an?|1) '+re.escape(self.items[0].name.lower()),
                    ' '.join(self.request.lower().split()).rstrip('.!'))"""


def insert(text, condition):
    assert text.count(ANCHOR)==1
    line, tail = ANCHOR.split("\n")
    return text.replace(ANCHOR, line+"\n            if limit=='' and "+condition+":\n                self.mandate='hold'\n"+tail)


def trial(text):
    return insert(text,"order_turn and "+DENIAL+" and "+SCOPE)


def broad(text):
    return insert(text,DENIAL)


def direct(text):
    return insert(text,"order_turn and "+DENIAL)


def forced(text):
    return insert(text,"order_turn and instruction=='no'")
