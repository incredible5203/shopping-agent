"""Disposable reply-state experiments. Input is a complete v28 source string."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / "v28-build"
OLD = runpy.run_path(str(BUILD/"candidate-Codex.py"))["RESPONSE"]
REVISION = r'''            if (limit:=self.mandate)!='' and (w:=words.strip().lower().rstrip('.!')):
                if (limit!='wait' or asking and (asking is True or not asking.start())) and (
                        asking and w in ('no','not yet','wait')
                        or re.fullmatch(r"(?:no[,.!] |please )?(?:do not|don['’]t|never) (?:pay|buy|check out|place the order)",w)):
                    if limit is None and answer in (words,{'reply':words},{'value':words}) and re.fullmatch(
                            r'(?:(?:may|can|shall|should) i (?:check out|place (?:the|your) order)|any (?:final |further )?instructions)\?',text.strip(),re.I):
                        self.mandate='hold'
                elif limit=='wait' or not re.fullmatch(r'(?:the )?(?:colou?r|size|material|texture) is fine',w):
                    self.mandate=None
'''


def unqualified(source):
    """Rejected. A free-form release can repurpose the next answer as literal text."""
    assert source.count(OLD) == 1
    return source.replace(OLD, REVISION)


NARROW = r'''            if (limit:=self.mandate)!='' and (w:=words.strip().lower().rstrip('.!')):
                q=answer in (words,{'reply':words},{'value':words}) and re.fullmatch(
                    r'(?:(?:may|can|shall|should) i (?:check out|place (?:the|your) order)|any (?:final |further )?instructions)\?',text.strip(),re.I)
                if (limit!='wait' or asking and (asking is True or not asking.start())) and (
                        asking and w in ('no','not yet','wait')
                        or re.fullmatch(r"(?:no[,.!] |please )?(?:do not|don['’]t|never) (?:pay|buy|check out|place the order)",w)):
                    if limit is None and q:
                        self.mandate='hold'
                elif limit=='wait' or not re.fullmatch(r'(?:the )?(?:colou?r|size|material|texture) is fine',w):
                    self.mandate=None if q and not self.shopper_words and re.fullmatch(r'yes|go ahead|i approve|(?:please )?(?:buy|order|pay)(?: now)?',w) else ''
'''


def extended(source):
    assert source.count(OLD) == 1
    return source.replace(OLD, NARROW)


COMPACT = (NARROW.replace("re.fullmatch(\n                    r'", "re.fullmatch(r'")
           .replace("if limit is None and q:\n                        self.mandate", "if limit is None and q: self.mandate")
           .replace("re.fullmatch(r'yes|go ahead|i approve|(?:please )?(?:buy|order|pay)(?: now)?',w)",
                    "w in ('yes','go ahead','i approve')"))


def change(source: str) -> str:
    """None marks a simple release whose next checkout decision can supersede it."""
    assert source.count(OLD) == 1
    return source.replace(OLD, COMPACT)
