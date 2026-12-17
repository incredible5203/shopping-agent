"""Disposable earlier-scope alternatives. Each match leaves the current mandate intact."""
from hashlib import sha256
from pathlib import Path
import sys

PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"


def patch(source,old,new,n=1):
    start=source.index("    def request_scope(self):")
    end=source.index("    def split_ends(",start)
    body=source[start:end]
    assert body.count(old)==n
    return source[:start]+body.replace(old,new)+source[end:]


def inscription(source):
    return patch(
        source,r"""('[\w -]+'|"[\w -]+")""",r"""('[\w ,:-]+'|"[\w ,:-]+")""")


def preference(source):
    old="or s in ('never mind','ask me anything you need'"
    return patch(source,old,r"or re.fullmatch(r'(i (like|prefer)|the recipient (likes|prefers)) [a-z]+',s) "+old)


def quantity(source):
    old="            elif s!='i have changed my mind':"
    return patch(source,old,r"""            elif not (scope or revised or no_edit) and re.fullmatch(r'(buy|order|find( the prices? of)?|browse for|show me) (one|an?|two|three|four|five|six|[1-9][0-9]?) [a-z]+',s):
                continue
"""+old)


def change(source):
    return quantity(inscription(preference(source)))


def unsafe(source):
    return patch(source,"return ''","continue",2)


if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes()
    assert sha256(raw).hexdigest()==PIN
    result=change(raw.decode())
    compile(result,"<source>","exec")
    with Path(sys.argv[2]).open("xb") as file:
        file.write(result.encode())
