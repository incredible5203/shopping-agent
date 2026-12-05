import os, re, json
D = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782"
OUT = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/rerun"
def saved(slot, stem):
    cands = [stem+".out", stem+"_output.txt", "out_"+stem+".txt"]
    m = re.match(r"(exp\d+b?)_", stem)
    if m: cands += [m.group(1)+"_output.txt", "out_"+stem+".txt"]
    for c in cands:
        p = os.path.join(D, slot, c)
        if os.path.exists(p): return open(p).read()
    if slot == "X0":
        txt = open(os.path.join(D, "X0", "results.txt")).read()
        parts = re.split(r"^===== (\S+)\n", txt, flags=re.M)
        d = dict(zip(parts[1::2], parts[2::2]))
        return d.get(stem+".py")
    return None
norm = lambda s: [l.rstrip() for l in re.sub(r"\d+\.\d+ ?(s|ms)\b","T",s).splitlines() if l.strip()]
rows=[]
for slot in ["S0","S1","M0","M1","X0","X1"]:
    for f in sorted(os.listdir(os.path.join(OUT, slot))):
        if not f.endswith(".new.out"): continue
        stem=f[:-8]; new=open(os.path.join(OUT,slot,f)).read(); old=saved(slot,stem)
        st = "nosaved" if old is None else ("same" if norm(old)==norm(new) else "CHANGED")
        rows.append((slot,stem,st))
for slot in ["S0","S1","M0","M1","X0","X1"]:
    print(slot, " ".join(f"{s}:{st}" for sl,s,st in rows if sl==slot))
