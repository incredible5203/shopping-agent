"""Shorten literal spellings on the common source while preserving typed constants."""
import ast
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tokenize

NUMBERS = {"1e-09":"1e-9", "1e-06":"1e-6", "6e-08":"6e-8", "1.8e-06":"1.8e-6",
           "1000000000.0":"1e9"}
AUTHORITY = {"request_scope", "read_budget", "record_spending", "note_reply", "purchase_hold", "_Limits"}


def change(source):
    tree = ast.parse(source)
    skip = {i for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))
            and n.name in AUTHORITY for i in range(n.lineno, n.end_lineno + 1)}
    lines = source.splitlines(keepends=True)
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    for i in reversed(range(len(tokens))):
        tok = tokens[i]
        line, col = tok.start
        if line in skip:
            continue
        if tok.type == tokenize.NUMBER and tok.string in NUMBERS:
            new = NUMBERS[tok.string]
            assert float(new).hex() == float(tok.string).hex()
            lines[line-1] = lines[line-1][:col]+new+lines[line-1][tok.end[1]:]
        if tok.type != tokenize.STRING or i < 2 or tokens[i-1].type != tokenize.NL:
            continue
        first = tokens[i-2]
        if first.type != tokenize.STRING or first.end[0] != line-1 or line-1 in skip:
            continue
        if not first.string.startswith((r"'\n\nPAYMENT EVIDENCE FROM STORE TOOLS ", r"r'before [^.?!]")):
            continue
        prefix = "r'" if first.string.startswith("r'") else "'"
        assert tok.string.startswith(prefix)
        joined = first.string[:-1]+tok.string[len(prefix):]
        assert ast.literal_eval(joined)==ast.literal_eval(first.string)+ast.literal_eval(tok.string)
        merged = lines[line-2][:first.start[1]]+joined+lines[line-1][tok.end[1]:]
        if len(merged.rstrip()) <= 165:
            lines[line-2], lines[line-1] = merged, ""
    result = "".join(lines)
    assert ast.dump(tree) == ast.dump(ast.parse(result))
    return result


def inspect(source):
    candidate = change(source)
    assert change(candidate) == candidate
    before, after = [compile(s, "<agent>", "exec") for s in (source, candidate)]
    def constant(value):
        if isinstance(value, type(before)):
            return fingerprint(value)
        if isinstance(value, (tuple, frozenset)):
            return type(value), type(value)(constant(k) for k in value)
        return type(value), value.hex() if isinstance(value, float) else value
    def fingerprint(code):
        return (code.co_name, code.co_qualname, code.co_argcount, code.co_kwonlyargcount,
                code.co_posonlyargcount, code.co_flags, code.co_names, code.co_varnames,
                code.co_freevars, code.co_cellvars, code.co_nlocals, code.co_stacksize,
                code.co_code, code.co_exceptiontable,
                tuple(constant(k) for k in code.co_consts))
    original=fingerprint(before)
    assert original==fingerprint(after)
    # Real arithmetic and the default's type must each remain significant to the check.
    for bad in (candidate.replace("1e-9", "1e-8", 1),
                candidate.replace("calm_after: float=1e9", "calm_after: float=1000000000", 1)):
        assert bad!=candidate
        assert original!=fingerprint(compile(bad, "<agent>", "exec"))
    return dict(control=sha256(source.encode()).hexdigest(), candidate=sha256(candidate.encode()).hexdigest(),
                saved=len(source.encode())-len(candidate.encode()), joined=source.count("\n")-candidate.count("\n"),
                replacements={k:source.count(k)-candidate.count(k) for k in NUMBERS},
                same_ast=True, same_code_and_typed_constants=True, idempotent=True,
                detected=["changed tolerance", "float default changed to equal integer"])


if __name__=="__main__":
    print(json.dumps({Path(p).name:inspect(Path(p).read_text()) for p in sys.argv[1:]}, indent=2))
