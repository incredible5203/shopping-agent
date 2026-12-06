"""SINGLE observe() record discovery on the real glasses search observation
(feedback 08713c8c..., task t-fc0b16b797) under several model path answers."""
import copy, json, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts")
import harness as h
ART = sys.argv[1] if len(sys.argv) > 1 else str(h.ROOT / "submitted/single_precision.py")
OUT = sys.argv[2] if len(sys.argv) > 2 else str(h.ROOT / "single/listings_probe_submitted.json")
mod = h.load_agent(ART, "single_lp")
fb = json.load(open(h.RAW / "free/feedback/08713c8c-3761-4894-8fd8-f390eb8925d0.json"))["response"]
call = fb["interaction"][0]["calls"][0]
obs = call["observation"]
per = lambda i: {"path": ["listings_set", i], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "price_path": ["price"], "stock_path": ["stock_ok"]}
cases = {
    "no_records_returned": {"records": []},
    "per_element_paths (correct)": {"records": [per(i) for i in range(4)]},
    "collection_path_only ['listings_set']": {"records": [{"path": ["listings_set"], "id_path": ["id"], "title_path": ["name"], "price_path": ["price"], "stock_path": ["stock_ok"]}]},
    "wildcard ['listings_set','*']": {"records": [{"path": ["listings_set", "*"], "id_path": ["id"]}]},
    "absolute id_path": {"records": [{"path": [], "id_path": ["listings_set", 0, "id"]}]},
    "records_not_list (typed-invalid)": {"records": {"path": ["listings_set"]}},
}
out = {}
for name, extracted in cases.items():
    m = mod.VerificationFSM(h.problem("t-fc0b16b797"), mod.InferenceModelPolicy(), [])
    m.step = 1
    m.sources[1] = {"role": "search", "tool": "find_goods", "args": copy.deepcopy(call["args"])}
    m.extract = lambda *a, value=extracted, **k: copy.deepcopy(value) if isinstance(value.get("records"), list) else None
    m.observe(copy.deepcopy(obs), {"name": "find_goods", "paths": {}}, "search")
    out[name] = sorted(m.discovered)
    print(name.ljust(42), len(m.discovered))
json.dump(out, open(OUT, "w"), indent=1)
