import re
QRE = re.compile(r'^\s*(?:what|which) (.+?) would you like for (?:the |your |a |an )?(.+?)\s*\?\s*$', re.I | re.S)
def parse_q(text):
    """property question -> (ordered props, item phrase) else None"""
    m = QRE.match(text or '')
    if not m:
        return None
    props = [p.strip().lower() for p in re.split(r',\s*|\s+or\s+', m.group(1)) if p.strip()]
    return props, m.group(2).lower().strip()
