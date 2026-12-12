import re
SLOT = re.compile(r"\b(?:what|which)\s+(.+?)\s+(?:would you like|would you prefer|do you (?:want|prefer|need|have)|should\b|are you\b|is (?:your|it)\b|for (?:the|your|a|an)\b|on (?:the|your)\b|matters?\b)", re.I)
PREF = re.compile(r"\b(?:preferences?|requirements?|needs?)\s+(?:on|for|regarding|about|in terms of)\s+(?:the\s+)?(.+?)(?:\s+(?:for|of)\s+(?:the|your)\b|\?|$)", re.I)
SEP = re.compile(r",|\bor\b|\band\b|/|;", re.I)
def sentences(msg):
    return [s for s in re.split(r'\?', msg) if s.strip()]
def width(msg):
    """(total properties named across all question sentences, number of question sentences with a slot, flags)"""
    total, nslots, flags = 0, 0, []
    qs = msg.count('?')
    for s in sentences(msg):
        m = SLOT.search(s) or PREF.search(s)
        if not m:
            continue
        slot = m.group(1)
        parts = [p for p in SEP.split(slot) if p.strip()]
        total += len(parts); nslots += 1
        if len(parts) > 1:
            flags.append('multi-in-slot')
    if nslots > 1:
        flags.append('several-questions')
    return total, nslots, flags
