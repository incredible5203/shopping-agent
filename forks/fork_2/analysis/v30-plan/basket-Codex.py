"""Disposable diagnostic. Preserve the exact resolution and fallback read sequence."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE.parent/"v29-review/evidence-Codex.py"))
PIN="d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"
ANCHOR="""        ranked = self.rank_unstated()
        read += ranked[1:-1]
"""
CHANGE="""        before=set(self.full) if (len(self.items)>1 and self.compare_facts() is True and not read
                 and not (self.pending_write or self.failed_edits or self.checkout_pending or self.checkout_quote_pending
                          or self.process or self.chosen or self.mandate or self.cancelled_order or self.bound)
                 and self.checkout_quote_start is None and self.pick_mode=='any') else None
        ranked = self.rank_unstated()
        read += ranked[1:-1]
        if before is not None and not ranked:
            fresh=[i for i in self.full if i not in before]
            if 0<len(fresh)<=2 and all(len(self.line_owners([i])[i])==1 for i in fresh):
                read += [f'{i}: '+self.show(self.full[i])[:1500] for i in fresh]
"""


def trial(text):
    return OLD["once"](text,ANCHOR,CHANGE)


def unsafe(text):
    return OLD["change"](text,"narrow")


def arms(text):
    assert trial(unsafe(text))==unsafe(trial(text))
    return dict(base=text, visible=trial(text), exchange=unsafe(text), both=trial(unsafe(text)))
