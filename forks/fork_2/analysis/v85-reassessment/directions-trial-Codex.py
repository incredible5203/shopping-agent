"""Disposable v85 cart trials. Source strings only. No installation or external calls."""
import ast


def _once(source, old, new):
    assert source.count(old) == 1, old[:100]
    return source.replace(old, new)


def factor(source: str) -> str:
    """Share the two cart field selectors after expanding the existing text helper."""
    left = source.index("    def line_keys(self,props,name,schema):")
    right = source.index("    def adding_calls(", left)
    methods = source[left:right]
    start = source.index("    def count_keys(self,props,name,schema):")
    reference = source[start:source.index("    def run_count_calls(", start)]
    helper = source.split("def _free_texts(props:dict[str,Any])->list[str]:", 1)[1].splitlines()[1].strip()
    expect = reference.replace("def count_keys(", "def line_keys(")
    assert helper.startswith("return[")
    expect = expect.replace("texts=_free_texts(props)", "texts=" + helper[6:])
    # Two local comprehension names, no references outside either comprehension.
    assert "for k,v in props.items()" in expect
    expect = expect.replace("for k,v in props.items()", "for k,s in props.items()")
    expect = expect.replace("isinstance(v,dict)", "isinstance(s,dict)").replace("_kinds(v)", "_kinds(s)")
    expect = expect.replace("not in v]", "not in s]").replace("v.get('enum')", "s.get('enum')").replace("v['enum']", "s['enum']")
    assert ast.dump(ast.parse(expect.strip())) == ast.dump(ast.parse(methods.strip()))
    return source[:left] + "    line_keys=count_keys\n" + source[right:]


READER = """    def cart_spec(self,name):
        props=self.tool_fields(name)
        if name==self.role('cart')and len(props)==3 and len(_free_texts(props))==1 and any(isinstance(v,dict)and v.get('type')=='integer'and'enum'not in v for v in props.values()):
            for key,field in props.items():
                if(isinstance(field,dict)and field.get('type')=='string'and set(field)=={'type','enum'}
                and _words(key)in('action','mode','operation','verb','verb type','step kind')
                and field['enum']in(['drop','place'],['remove','add'],['discard','plus'])):
                    if any(x in str(t['function'].get('description')).lower()for t in self.tools if t['function']['name']==name for x in field['enum']):return props
                    return{**props,key:{**field,'enum':field['enum'][::-1]}}
        return props
"""


def behavior(source: str) -> str:
    """Read a local semantic order on exact, unambiguous three-field line contracts."""
    source = _once(source, "    def cart_sets(self,name:str)->bool:", READER + "    def cart_sets(self,name:str)->bool:")
    for method in ("cart_calls", "fix_counts", "whole_removal", "note_cart", "cart_moves"):
        left = source.index(f"    def {method}(")
        right = source.index("\n    def ", left)
        block = source[left:right]
        if method in ("cart_calls", "fix_counts"):
            block = _once(block, "props=schema.get('properties')or{}", "props=self.cart_spec(name)")
        else:
            key = "cart" if method == "cart_moves" else "name"
            old, = [line.strip() for line in block.splitlines() if line.strip().startswith("spec=")]
            assert "self.schemas" in old and ".get('properties')" in old
            block = _once(block, old, f"spec=self.cart_spec({key})")
        source = source[:left] + block + source[right:]
    return source


def patch(source: str) -> str:
    return behavior(factor(source))
