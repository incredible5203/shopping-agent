"""One reversible source-space control. No changes inside string tokens."""
import io, tokenize
from core20 import *

@lru_cache(None)
def layout(short=False):
    src=SOURCE.decode()
    lines=src.splitlines(keepends=True)
    keep=set()
    for f in ast.walk(ast.parse(src)):
        if not isinstance(f,ast.FunctionDef):continue
        if not short or " -> " in lines[f.lineno-1]:keep.add(f.lineno)
        if f.name in ('merge_twins','category_key','basket_issue','stated_fit','states_needs',
                      'unspelled','act','offer_matches','current_offer_tool','__init__') or any(
                      f.lineno<=k<=f.end_lineno for k in (2203,2285,8274)):
            keep.update(range(f.lineno,f.end_lineno+1))
    offsets=[]
    for token in tokenize.generate_tokens(io.StringIO(src).readline):
        if token.type!=tokenize.OP or token.string!=',':continue
        row,col=token.end
        line=lines[row-1]
        if line[col:col+1]==' ' and not line[col+1].isspace() and row not in keep:
            offsets.append((row-1,col))
    for k,i in reversed(offsets):
        lines[k]=lines[k][:i]+lines[k][i+1:]
    result=''.join(lines)
    assert ast.dump(ast.parse(src))==ast.dump(ast.parse(result))
    units=bytecode(*(compile(x,'<store>','exec',dont_inherit=True) for x in (src,result)))
    raw=result.encode()
    return result,dict(bytes=len(raw),units=units,saved=len(SOURCE)-len(raw),sha256=sha(raw))
