import ast, re, sys
for path, cls, patch in (("/work/_tensor/oro/private/oro/miners/01_single_precision/agent.py", "VerificationFSM", "diff_s0.patch"),
                         ("/work/_tensor/oro/private/oro/miners/01_single_precision/agent_v1.py", "PrecisionProofs", "diff_s1.patch")):
    tree = ast.parse(open(path).read())
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls)
    defined = {n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assigned = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self" and isinstance(n.ctx, ast.Store): assigned.add(n.attr)
    added = "".join(l[1:] for l in open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-single/" + patch) if l.startswith("+") and not l.startswith("+++"))
    used = set(re.findall(r"self\.([A-Za-z_]\w*)", added))
    missing = sorted(u for u in used if u not in defined and u not in assigned)
    print(cls, "self.* names in added lines:", len(used), "missing:", missing)
