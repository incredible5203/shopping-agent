"""Handle a direct instruction to verify payable prices independently of renewal."""


def apply(s):
    marker = "            event['price'].update(lines)\n            self.approved_sig = None"
    assert s.count(marker)==1
    return s.replace(marker,marker+r'''
        if any(re.fullmatch(r'(?:please )?(?:re ?check|check|verify|confirm) (?:the |your )?(?:(?:new|current|latest|updated|final|payable) )+(?:prices?|total|cost|amount(?: due| payable)?)(?: before (?:retrying|ordering|checkout|trying again))?',_words(clause)) for clause in re.split(r'[.;!\n]',notice)):
            event['price'].update(lines)''')
