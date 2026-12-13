# Re-runs build_fork.py's checks for fork_2 on a given version file without writing dist/ (read-only).
import sys
sys.dont_write_bytecode = True
import importlib.util, json, hashlib, ast
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
spec = importlib.util.spec_from_file_location('build_fork', ROOT/'forks/fork_1/build_fork.py')
bf = importlib.util.module_from_spec(spec); spec.loader.exec_module(bf)
bf.use_line('fork_2')
art = ROOT/'forks/fork_2'/sys.argv[1]
payload = art.read_bytes(); text = payload.decode('utf-8', errors='strict'); tree = ast.parse(text)
report = {"artifact": str(art.relative_to(ROOT)), "artifact_bytes": len(payload), "artifact_sha256": hashlib.sha256(payload).hexdigest(),
  "size_ok": len(payload) < bf.LIMIT, "agent_main": any(isinstance(n, ast.FunctionDef) and n.name == "agent_main" for n in tree.body),
  "security_faults": bf.security(tree) + bf.dunder_strings(tree), "identity_findings": bf.identities(text),
  "explanatory_text": bf.explanatory_text(text), "team_identity": bf.new_identity(tree)[0]}
rows = [{"artifact": str(bf.CONTROL.relative_to(ROOT)), "family": "source", "slot": bf.LINES['fork_2']["control_slot"]}]
if bf.ANCESTOR is not None:
    rows.append({"artifact": str(bf.ANCESTOR.relative_to(ROOT)), "family": "public", "slot": bf.LINES['fork_2']["ancestor_slot"]})
for other in sorted(bf.LINES):
    if other == 'fork_2': continue
    base = ROOT/'forks'/other
    for path in [base/'dist'/'agent.py'] + sorted(base.glob('agent_v*.py')):
        if path.exists():
            rows.append({"artifact": str(path.relative_to(ROOT)), "family": "other_fork", "slot": f"{other}.{path.stem if path.parent == base else 'dist'}"})
rows += [{"artifact": c["artifact"], "family": "team", "slot": c["family"] + "." + c["slot"]} for c in json.loads(bf.SIX.read_text())["candidates"]]
seen = {p.resolve() for p in (bf.ANCESTOR, bf.CONTROL) if p is not None}
for path in sorted((ROOT/'winners').rglob('agent.py')):
    if path.resolve() in seen or "06b14521-bc31-7f42-8000-069331c82c0b" in str(path): continue
    seen.add(path.resolve())
    rows.append({"artifact": str(path.relative_to(ROOT)), "family": "public", "slot": path.parent.name})
mine = bf.features(art); pairs = []
for row in rows:
    try: theirs = bf.features(ROOT/row["artifact"])
    except (SyntaxError, UnicodeDecodeError, ValueError): continue
    a, fa, pa = mine; b, fb, pb = theirs
    pairs.append({"against": row["family"]+"."+row["slot"], "structural_jaccard": round(len(a&b)/len(a|b),6) if a|b else None,
                  "prompt_jaccard": round(len(pa&pb)/len(pa|pb),6) if pa|pb else None,
                  "identical_functions": sum(len(fa[k])*len(fb[k]) for k in set(fa)&set(fb))})
pairs.sort(key=lambda p: -(p["structural_jaccard"] or 0))
report["compared"] = len(pairs); report["similarity"] = pairs[:8]
wc = max(p["structural_jaccard"] or 0 for p in pairs); wp = max(p["prompt_jaccard"] or 0 for p in pairs)
report["similarity_ok"] = wc <= bf.SIMILARITY_CEILING and wp <= bf.SIMILARITY_CEILING
report["ok"] = bool(report["size_ok"] and report["agent_main"] and not report["security_faults"] and not report["explanatory_text"] and not report["identity_findings"] and not report["team_identity"] and report["similarity_ok"])
print(json.dumps(report, indent=1))
