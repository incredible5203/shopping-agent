"""Pin individual alternatives for the pre-checkout duty regression found in DJ."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'v4-plan'))
import evaluate as e

# No single answer can establish the completion of a different duty.
SHAPE = """len(self.process)==1 and self.process[0].get('messages')==1 and self.process[0].get('reply') is True"""
SIMPLE = r"""re.fullmatch(r'(?:get|obtain|ask for|wait for) (?:my )?(?:explicit )?(?:approval|permission|consent)(?: before (?:ordering|placing (?:the |my )?order|checkout|buying)| to (?:buy|order|pay))?[.!]?',self.process[0]['step'],re.I)"""


def restrict(src, shape=True, simple=True):
    anchor = 'if plain and self.msg_used==self.msg_limit'
    assert src.count(anchor) == 1
    terms = [SHAPE] if shape else ['self.process']
    if simple:
        terms.append(SIMPLE)
    return src.replace(anchor, anchor+' and '+' and '.join(terms))


def variant(name):
    if name in ('v3','D','J','DJ'):
        return e.trial(name)
    if name in ('broad_neutral','purchase','unshared'):
        src = e.trial('v3') if name=='broad_neutral' else purchase(e.trial('J'))
        return src if name=='unshared' else e.space.factor(src, 6)[0]
    assert name in ('shape','simple','limited','neutral','combined')
    src = e.trial('v3') if name=='neutral' else restrict(e.trial('J'), name!='simple', name!='shape')
    if name in ('neutral','combined'):
        return e.space.factor(src, 4)[0]
    return src


# Recognize only the instruction to ask for permission to perform a purchase.
# Reject additional topics, qualifiers, sides of a choice and ordered substeps.
PURCHASE = r"""re.fullmatch(r"(?:please )?(?:get|obtain|seek|request|require|need|ask (?:me )?for|wait for) (?:(?:my|(?:the )?(?:shopper|customer|buyer)(?:'s)?) )?(?:explicit )?(?:order |purchase )?(?:approval|permission|consent)(?: (?:before (?:you )?|to |for (?:the )?)(?:ordering|plac(?:e|ing) (?:the |my |an )?order|checkout|buying|paying|purchasing|buy|order|pay|purchase))?[.!]?",self.process[0]['step'],re.I)"""


def purchase(src):
    out = restrict(src)
    assert out.count(SIMPLE)==1
    return out.replace(SIMPLE, PURCHASE)


ARMS = ('v3','D','J','DJ','shape','simple','limited','neutral','combined',
        'broad_neutral','unshared','purchase')


if __name__ == '__main__':
    from hashlib import sha256
    for name in ARMS:
        raw = variant(name).encode()
        (Path(sys.argv[1])/(name+'.py')).write_bytes(raw)
        print(name,len(raw),sha256(raw).hexdigest())
