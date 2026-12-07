import os, re, difflib
S = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single"
N = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/r16rerun"
pairs = []
for f in sorted(os.listdir(N + "/probes")):
    if f.endswith(".out"): pairs.append((S + "/" + f, N + "/probes/" + f))
for f in sorted(os.listdir(N + "/anthony")):
    if f.endswith(".out"): pairs.append((S + "/anthony_patched/" + f.replace(".out", ".new.out"), N + "/anthony/" + f))
def norm(s): return re.sub(r"0x[0-9a-f]+", "0x", s)
for a, b in pairs:
    A, B = open(a).read().splitlines(), open(b).read().splitlines()
    d = [l for l in difflib.unified_diff(A, B, lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
    print(f"{os.path.basename(b):28} saved={len(A):4} new={len(B):4} changed_lines={len(d)}")
