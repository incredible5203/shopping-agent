"""Extend the P2 resolver with explicit, scoped public contract language."""

MAPPING = r'''                    start = r'(?:^|[.;\n])\s*(?i:(?:use|set)\s+)?'
                    bound = re.escape(path) + r'\s*(?:[=:]|to\s+|in\s*\[)\s*'
                    tail = r"""['"]?""" + token + r"""['"]?\]?(?:\s*[:=]\s*|\s+(?:(?i:means|to|for)\s+)?)([^.;\n]+)"""
                    phrases = re.findall(start+bound+tail, doc) + re.findall(start+tail, prop.get('description') or '')
                    for phrase in phrases:
'''

CONFLICT = '''                    if len(votes) > 1:
                        roles.add(None)
                        picks.clear()
                        break
                    if not build and (type(x) != type(value) or x != value):
                        continue
'''


def patch(src: str) -> str:
    a = src.index('    def ending(self, name, args, build=None):')
    b = src.index('    def is_buy(self, name, args):', a)
    body = src[a:b]
    begin = body.index('                    pattern = ')
    end = body.index('                        label = _words(phrase)', begin)
    body = body[:begin] + MAPPING + body[end:]
    begin = body.index("                    if field in orders + declines")
    end = body.index("                    token = ", begin)
    body = body[:begin] + """                    question = _words(prop.get('description'))
                    for cue in (field, question[11:] if question.startswith('whether to ') else ''):
                        if cue in orders + declines and text in ('yes','no','true','false'):
                            votes.add((cue in orders) == (text in ('yes','true')))
""" + body[end:]
    for old, new in [
        ("'order', 'commit')", "'order', 'commit', 'make purchase', 'buy cart', 'finalize order', 'place the order', 'purchase the cart')"),
        ("'stand down', 'pass')", "'stand down', 'pass', 'decline purchase', 'skip purchase', 'do not buy', 'do not purchase', 'end without purchase', 'end without a purchase', 'finish without buying')"),
        ("                    if not build and (type(x) != type(value) or x != value):\n                        continue\n", ''),
        ('                    if build:\n', CONFLICT + '                    if build:\n'),
    ]:
        assert body.count(old) == 1
        body = body.replace(old, new)
    return src[:a] + body + src[b:]
