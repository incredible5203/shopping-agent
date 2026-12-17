"""Last cleanup. Keep callable APIs, quantity-fix counters and the retry guard intact."""
import ast
import re
from textwrap import dedent


def patch(src):
    nodes = list(ast.walk(ast.parse(src)))
    lines = src.splitlines(keepends=True)
    lifted = []
    for name,replacement in (('named','_existing_key'),('bare','_singular_words')):
        assert replacement not in src
        definitions = [n for n in nodes if isinstance(n,ast.FunctionDef) and n.name==name]
        assert len(definitions)==2 and ast.dump(definitions[0])==ast.dump(definitions[1])
        for node in definitions:
            assert node.col_offset==8 and len(node.body)==1
            body = dedent(''.join(lines[node.lineno-1:node.end_lineno]))
            for i in range(node.lineno-1,node.end_lineno):
                lines[i]=''
            owner, = [f for f in nodes if isinstance(f,ast.FunctionDef) and node in f.body]
            for i in range(owner.lineno-1,owner.end_lineno):
                lines[i]=re.sub(r'\b'+name+r'\(',replacement+'(',lines[i])
        lifted.append(body.replace('def '+name+'(', 'def '+replacement+'('))
    src=''.join(lines).replace('class Cairn:\n','\n'.join(lifted)+'\nclass Cairn:\n')
    for key in ('v21_qty_refused','v21_total_added','decline_review_on'):
        assert src.count("'"+key+"'")== (2 if key=='decline_review_on' else 1)
    for line in ("        obj.__dict__['v21_qty_refused'] = obj.step\n",
                 "                obj.__dict__['v21_total_added'] = text[:160]\n"):
        assert src.count(line)==1
        src = src.replace(line,'')
    start = "        self.__dict__['decline_review_on'] = True\n        try:\n"
    end = "        finally:\n            self.__dict__['decline_review_on'] = False\n"
    head,body=src.split(start)
    body,tail=body.split(end)
    assert '        except' not in body and 'finally:' not in body
    return head+''.join(line[4:] for line in body.splitlines(keepends=True))+tail
