"""Make indentation consistent inside the catalog classes and prove behavior preservation."""
from pathlib import Path
from functools import lru_cache
import ast
import json
import re
import sys
import types
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"v52"),str(HERE.parent/"v50")]
import pin52 as b
import correction50

def layout(src):
    start=src.index("class CatalogRows:")
    mid=src.index("class CatalogPages:")
    stop=src.index("class SearchStore:")
    # CatalogRows already has two spaces at the first method level.
    def adjust(code,first):
        def replace(m):
            count=len(m[0])-first
            depth,tail=divmod(count,4)
            return " "*(6+2*depth+tail)
        return re.sub("^ {"+str(first)+",}",replace,code,flags=re.M)
    return src[:start]+adjust(src[start:mid],6)+adjust(src[mid:stop],8)+src[stop:]

@lru_cache(None)
def original():
    raw=b.approved()
    assert b.source("agent.py")==b.source("dist/agent.py")==raw
    return raw

def check(raw):
    with patch.object(correction50,"layout",layout):units=correction50.units(raw)
    after=layout(raw)
    assert len(raw.splitlines())==len(after.splitlines())
    assert all(x.lstrip(" ")==y.lstrip(" ") for x,y in zip(raw.splitlines(),after.splitlines(),strict=True))
    return dict(before=b.digest(raw.encode()),after=b.digest(after.encode()),bytes=len(after.encode()),
                saved=len(raw.encode())-len(after.encode()),compiled=units)

if __name__=="__main__":
    result=check(original())
    print(result,flush=True)
    file=HERE/"space.json"
    if "--record" in sys.argv:file.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    assert result==json.loads(file.read_bytes())
