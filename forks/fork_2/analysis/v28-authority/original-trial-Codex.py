"""Temporary alternatives for the original request grammar on the scr trial."""


def patch(source, old, new):
    start=source.index("    def request_scope(self):")
    end=source.index("    def split_ends(",start)
    scope=source[start:end]
    assert scope.count(old)==1,old
    return source[:start]+scope.replace(old,new)+source[end:]


def contrast(source):
    return patch(source,'r"(do not|don\'t|never) ',
                 'r"((pick|choose) any (colou?r|size|material),? but |actually, )?(do not|don\'t|never) ')


def preparation(source):
    return patch(source,"|just looking|","|just prepare my (cart|basket)|just looking|")


def inscription(source):
    old="elif s in ('never mind',"
    new="""elif re.fullmatch(r'''the (printed )?(title|label|caption) (is|reads) ('[\\w -]+'|"[\\w -]+")''',s) or s in ('never mind',"""
    return patch(source,old,new)


def negatives(source):
    return preparation(contrast(source))


def change(source):
    return inscription(negatives(source))


def numerical(source):
    """A later cap does not confer positive authority to amend the cart or pay."""
    at="            elif s=='only proceed upon hearing back from me':"
    return patch(source,at,
                 "            elif scope in ('stop','hold') and re.fullmatch(r'do not check out if the (cost|total) exceeds [0-9]{1,9} us cents',s):\n"
                 "                continue\n"+at)


def coexist(source):
    """Keep the original action and numerical condition independent in both orders."""
    at="elif scope in ('stop','hold') and re.fullmatch(r'do not check out if"
    return patch(numerical(source),at,"elif re.fullmatch(r'do not check out if")


def unsafe(source):
    # Unknown text may attribute a command to a label or supersede an earlier prohibition.
    return patch(source,"                else:\n                    return ''",
                 "                else:\n                    continue")
