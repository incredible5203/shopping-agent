"""Separate evidence of a duplicate refusal from changes to the store or order."""
from pathlib import Path
import runpy

stock = runpy.run_path(str(Path(__file__).resolve().parent/'stock/trial.py'))


def extend(src, mode):
    assert mode in ('read','named','context')
    src=stock['change'](src,'sticky')
    old="                if name==buy and order and not data.get('finished'):\n"
    body="""                if self.stale_order:
                    o=data['observation']
                    if name not in reads or not isinstance(o,dict) or not any(o==r for r in self.rows.values()):
                        self.stale_order=None
"""
    assert src.count(old)==1
    src=src.replace(old,body+old)
    # A transport error with no observation must leave room for recovery.
    marker="        self.env.safe_read = name in reads\n"
    src=src.replace(marker,marker+"        if name not in reads:self.stale_order=None\n")
    src=src.replace("if name not in reads or not isinstance(o,dict)","if not isinstance(o,dict)")
    if mode=='read':
        return src
    pattern=stock['PATTERN']
    noun,verb=pattern.split(' (?:is|has|are|have) ')
    assert src.count("r'"+pattern+"'")==1
    joined="r'(?:'+'|'.join(map(re.escape,self.cart_lines))+r'|"+noun+") (?:is|has|are|have) "+verb+"'"
    src=src.replace("r'"+pattern+"'",joined).replace("o in (dict(ok=False,notice=t)", "o in (t,dict(ok=False,notice=t)")
    if mode=='context':
        src=src.replace("(?:[.,] (?:please )?",r"(?:[.,].*? (?:please )?")
    return src


def wire(src):
    out=stock['change'](src)
    guard="""        if self.stale_order and self.cart_lines==self.stale_order:
            return False
"""
    before='            if order and (self.stopped()'
    assert out.count(guard)==out.count(before)==1
    return out.replace(guard,'').replace(before,'            if order and (self.stale_order==self.cart_lines or self.stopped()')
