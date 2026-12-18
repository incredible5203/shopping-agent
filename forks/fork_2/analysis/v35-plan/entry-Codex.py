"""Generate disposable compound-instruction and post-choice guard variants."""
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = '8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25'
AT = "            if self.cart_lines:\n                self.note_exclusions(words)"
OFFER = "                self.failed_edits += 1\n                return\n        decision = self.ending_action(name, args)\n"
RULE = r"""            if scoped and not topic and len(self.items)==1 and (m:=re.fullmatch(r"i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,2}\. (leave (?:the|my) (?:cart|basket) alone\. )?i(?: will|'ll) (?:pay|handle payment) myself",instruction)):
                self.mandate='stop' if m[1] or limit=='stop' else 'hold'
"""
CHECK = """            if self.mandate=='stop' and not self.is_refuse(name,args):
                self.edit_hold='Shopping cancelled'
                return
"""


def apply(text, reader=True, check=True):
    if reader:
        assert text.count(AT)==1
        text = text.replace(AT, RULE+AT)
    if check:
        assert text.count(OFFER)==1
        text = text.replace(OFFER, OFFER.replace('        decision = ',CHECK+'        decision = '))
    return text


def pending(text):
    """Diagnostic. Limit personal-payment-only replies to a pending selection duty."""
    old = ',instruction)):\n'
    assert RULE.count(old)==1
    return apply(text).replace(RULE,RULE.replace(old,',instruction)) and (m[1] or self.choice_due()):\n'))
