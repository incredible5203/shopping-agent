"""Plan-only full receipt hold for ordinary payment warnings."""
anchor = '    rules=dict(state=state,stop=stop,forbid=forbid,retry=no_retry,safe=safe)\n'
addition = r"""    if len(words)==1 and 'terms' not in o and not (getattr(self,'early_terms',()) or getattr(self,'unknown_terms',False)):
      progress=r'(?:the |your )?(?:transaction|payment|transfer|charge|order) (?:is )?in progress'
      blanket=r'(?:do not|never) (?:use|send|make|perform|issue|take) (?:any )?(?:more|further|additional) (?:actions|tools|commands|requests|calls)'
      if re.fullmatch(progress+r'[.!;] '+no_retry+r'[.!;] '+blanket+r'[.!]?',words[0].strip().lower()):
        self.hold_exit=True
        return
"""
def apply(source):
    if source.count(anchor) != 1 or addition in source:
        raise ValueError('Expected one unmodified payment warning parser')
    return source.replace(anchor, addition + anchor)
