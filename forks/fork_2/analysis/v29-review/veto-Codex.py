"""Keep a delivered, explicit cancellation effective before the next cart mutation."""
from pathlib import Path
import runpy

M=runpy.run_path(str(Path(__file__).with_name("target-Codex.py")))
S,once=M["S"],M["once"]


def change(text):
    key="            if self.cart_lines:\n                self.note_exclusions(words)"
    text=once(text,key,r"""            if (self.cancelled_order and re.fullmatch(r'(?:no,? |please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)[.! ]*',words.strip(),re.I)
                    and re.fullmatch(r'(?:any (?:final |further )?instructions|(?:may|can|shall|should) i (?:check out|place (?:the|your) order))\?',text.strip(),re.I)
                    and (answer in (words,{'reply':words},{'value':words}) or isinstance(answer,dict)
                    and answer.get('delivered') is True and answer=={'reply':words,'delivered':True})):
                self.mandate='stop'
"""+key)
    return text


def sticky(text):
    key="            self.record_spending(words, 'shopper reply')"
    text=once(text,key,"""            stopped=self.mandate=='stop' and bool(self.cancelled_order)
"""+key)
    key="            if self.cart_lines:\n                self.note_exclusions(words)"
    return once(text,key,"""            if stopped: self.mandate='stop'
"""+key)


def primary(text):
    return sticky(change(text))
