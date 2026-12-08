"""P2: next-blocker chain on the delivered bytes (S0 v24, S1 v21), replay-layer normalisation only.

Usage: python3 p2_chain.py STAGE [VERSION ...]
  STAGE = control | per-response normaliser set name (see NORMS / SETS).
For each goal and each recorded single.request response R_i (real output), the episode is run with R_i,
transformed by the cumulative normaliser set, as the answer to the engine's FIRST single.request call.
Any later single.request call gets no answer (so a failed compile ends the episode); every other task
(observe / relation / reply / search) goes to an honest scripted responder: the team's r16
``single_responder`` (honest mode), with an honest relation reader for the real contract's own
condition rows (field resolution and value+unit equality; ordering relations left to the runtime).
"control" runs the scripted contract too (matched control: same world, same engine, same responder).
"""
import copy, json, re, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import rlib
L = rlib.L
from test_six_candidate_r16_single_live_acceptance import single_responder


# ---------------------------------------------------------------- normalisers (replay layer only)
def n_empty_paths(v, notes):
    """S0 proposal 1: an EMPTY path list is an unbound slot (drop only exact []); everything else untouched."""
    for tool in v.get("tools", []) if isinstance(v.get("tools"), list) else []:
        paths = tool.get("paths") if isinstance(tool, dict) else None
        if isinstance(paths, dict):
            for key in [k for k, p in paths.items() if p == []]:
                del paths[key]
                notes.append(f"drop empty paths.{key} on {tool.get('name')}")


def n_int_order(v, notes):
    """S1 proposal: an integer criterion `order` is a precedence rank; accept only distinct positive ints,
    sort criteria by it and drop the key. Anything else (ties, non-int, bool) stays and is rejected."""
    obj = v.get("objective")
    crit = obj.get("criteria") if isinstance(obj, dict) else None
    if not isinstance(crit, list) or not crit:
        return
    ranks = [c.get("order") for c in crit if isinstance(c, dict) and "order" in c and not isinstance(c.get("order"), list)]
    if not ranks:
        return
    if all(type(r) is int and r > 0 for r in ranks) and len(ranks) == len(crit) and len(set(ranks)) == len(ranks):
        crit.sort(key=lambda c: c["order"])
        for c in crit:
            del c["order"]
        notes.append(f"int order {ranks} -> criteria precedence")


def _fold_unit(u):
    words = re.sub(r"[_\s]+", " ", str(u).casefold()).strip().split(" ")
    return " ".join(w[:-1] if w.endswith("s") and len(w) > 2 else w for w in words)


QUERY = {}


def n_unit_literal(v, notes):
    """S0 N2 (NOT in the record): rules.money_unit that differs from the source budget literal only by
    case, '_'/space or a plural 's' is replaced by that exact literal, and only when the source states
    exactly one '<rules.budget> <literal>' span. Different units, other amounts or several spans: untouched."""
    rules = v.get("rules")
    if not isinstance(rules, dict) or not isinstance(rules.get("money_unit"), str):
        return
    amount = rules.get("budget")
    if type(amount) is not int:
        return
    spans = re.findall(rf"(?<![\d.]){amount}\s+((?:US\s+)?[A-Za-z]+)", QUERY["q"])
    spans = sorted(set(spans))
    if len(spans) == 1 and rules["money_unit"] != spans[0] and _fold_unit(rules["money_unit"]) == _fold_unit(spans[0]):
        notes.append(f"money_unit {rules['money_unit']!r} -> source literal {spans[0]!r}")
        rules["money_unit"] = spans[0]


def n_budget_object(v, notes):
    """S1 N3 (NOT in the record): rules.budget given as {amount, money_unit|unit, relation|op} becomes the
    number only if amount is a number, its unit equals rules.money_unit exactly, and its relation is an
    inclusive 'not over'/le consistent with budget_strict false (or strict lt/'under' with true)."""
    rules = v.get("rules")
    b = rules.get("budget") if isinstance(rules, dict) else None
    if not isinstance(b, dict):
        return
    amount = b.get("amount")
    unit = b.get("money_unit", b.get("unit"))
    rel = str(b.get("relation", b.get("op", ""))).casefold()
    inclusive = rel in {"not over", "le", "<=", "at most"}
    strict = rel in {"lt", "<", "under", "below"}
    if type(amount) in {int, float} and unit == rules.get("money_unit") and (inclusive and rules.get("budget_strict") is False or strict and rules.get("budget_strict") is True):
        rules["budget"] = amount
        notes.append(f"budget object -> {amount} ({rel})")


def n_unit_rejoin(v, notes):
    """S0 N3 (NOT in the record): an eq condition whose numeric value+unit concatenation appears verbatim
    in its own quote (e.g. 5 + 'V' and quote '...read 5V...') becomes that source literal with no unit."""
    for item in v.get("items", []) if isinstance(v.get("items"), list) else []:
        for c in item.get("constraints", []) if isinstance(item, dict) else []:
            if isinstance(c, dict) and c.get("op", "eq") == "eq" and type(c.get("value")) in {int, float} and isinstance(c.get("unit"), str) and c["unit"]:
                for lit in (f"{c['value']}{c['unit']}", f"{c['value']} {c['unit']}"):
                    if re.search(rf"(?<![\w.]){re.escape(lit)}(?!\w)", str(c.get("quote", ""))):
                        notes.append(f"value {c['value']!r}+unit {c['unit']!r} -> source literal {lit!r}")
                        c["value"], c["unit"] = lit, ""
                        break


def n_s1_tool_shapes(v, notes):
    """S1 N4 (NOT in the record): selectors [] -> {}; a null path is an unbound slot (dropped); a bare-string
    path equal to one declared parameter of that tool -> [param]; a fixed arg whose value is only a JSON
    schema type word ('string', 'integer >= 1', 'string|null') is a placeholder and is dropped.
    Kept strict: any other string/dotted path, non-list paths, real fixed values."""
    schemas = QUERY.get("schemas", {})
    for t in v.get("tools", []) if isinstance(v.get("tools"), list) else []:
        if not isinstance(t, dict):
            continue
        props = schemas.get(t.get("name"), {})
        if t.get("selectors") == []:
            t["selectors"] = {}; notes.append(f"selectors [] -> {{}} on {t.get('name')}")
        if isinstance(t.get("paths"), dict):
            for k in list(t["paths"]):
                p_ = t["paths"][k]
                if p_ is None:
                    del t["paths"][k]; notes.append(f"null paths.{k} dropped on {t.get('name')}")
                elif isinstance(p_, str) and p_ in props:
                    t["paths"][k] = [p_]; notes.append(f"paths.{k} {p_!r} -> [{p_!r}] on {t.get('name')}")
        if isinstance(t.get("args"), dict):
            for k in list(t["args"]):
                a = t["args"][k]
                if isinstance(a, str) and re.fullmatch(r"(?:string|integer|number|boolean)(?:\s*\|\s*null)?(?:\s*>=\s*\d+)?", a.strip()):
                    del t["args"][k]; notes.append(f"placeholder arg {k}={a!r} dropped on {t.get('name')}")


def n_self_order(v, notes):
    """S0 N4 (NOT in the record): a criterion `order` list whose every entry is the criterion's own field
    name (e.g. field 'price', order ['price']) ranks no value; drop it. Value lists stay untouched."""
    obj = v.get("objective")
    for c in obj.get("criteria", []) if isinstance(obj, dict) else []:
        if isinstance(c, dict) and isinstance(c.get("order"), list) and c["order"] and all(str(o).lstrip("@") == str(c.get("field", "")).lstrip("@") for o in c["order"]):
            notes.append(f"order {c['order']} on field {c.get('field')!r} is a self-reference -> []")
            c["order"] = []


def n_drop_bad_decline_scope(v, notes):
    """S0 N5 (NOT in the record): an OPTIONAL decline_scope (extra authority to decline after finite searches)
    whose quote does not state that authority is dropped, so the normal decline proof applies. Dropping can only
    remove authority; it never grants any."""
    ds = v.get("decline_scope")
    if ds is None:
        return
    q = str(ds.get("quote", "")) if isinstance(ds, dict) else ""
    ok = bool(re.search(r"\b(?:after|once|following|limited)\b", q, re.I) and re.search(r"\b(?:queries|searches|search)\b", q, re.I) and re.search(r"\bdecline\b", q, re.I))
    if not ok:
        del v["decline_scope"]; notes.append(f"invalid optional decline_scope dropped (quote {q[:40]!r})")


NORMS = {"drop_bad_decline_scope": n_drop_bad_decline_scope, "self_order": n_self_order, "unit_rejoin": n_unit_rejoin, "s1_tool_shapes": n_s1_tool_shapes, "empty_paths": n_empty_paths, "int_order": n_int_order, "unit_literal": n_unit_literal, "budget_object": n_budget_object}
EXTRA = {}   # later stages register further normalisers here (see bottom)


def make_transform(names, cap_emulation):
    def transform(body, entry, payload):
        text = rlib.content_of(body)
        notes = []
        finish = body["choices"][0].get("finish_reason")
        try:
            value = json.loads(text)
        except (TypeError, ValueError):
            entry["norm"] = ["non-json: no benign normalisation"]
            return body
        if not isinstance(value, dict):
            return body
        for name in names:
            (NORMS.get(name) or EXTRA[name])(value, notes)
        items = value.get("items") if isinstance(value.get("items"), list) else []
        if len(items) == 1 and isinstance(items[0], dict) and "id" in items[0]:
            QUERY["item_id"] = str(items[0]["id"])
        new_finish = None
        if cap_emulation and finish == "length":
            new_finish = "stop"
            notes.append("finish=length with a closed JSON object -> stop (cap-raise emulation)")
        entry["norm"] = notes
        if not notes:
            return body
        return rlib.with_content(body, json.dumps(value), new_finish)
    return transform


# ---------------------------------------------------------------- honest scripted responder
def norm_text(x):
    return re.sub(r"[^a-z0-9.+/-]", "", str(x).casefold())


def singular(s):
    return s[:-1] if s.endswith("s") else s


def same_value(actual, value, unit):
    a = norm_text(actual)
    options = [value] if not isinstance(value, list) else value
    for option in options:
        for cand in (norm_text(option), norm_text(f"{option}{unit or ''}")):
            if cand and (a == cand or singular(a) == singular(cand)):
                return True
        if isinstance(option, bool) and isinstance(actual, bool):
            return option == actual
    return False


def honest_relation(world, ctx):
    raw = ctx["listing"]["raw"]
    facts = raw.get("facts", {}) if isinstance(raw.get("facts"), dict) else {}
    out = []
    for item in ctx["items"]:
        values, bindings = [], []
        for row in item.get("constraints", []):
            op = row.get("op", "eq")
            if op not in {"eq", "ne", "one_of"}:
                continue        # ordering relations: the runtime's own measurement
            field = str(row.get("field", "")).replace("@product.", "")
            key = next((k for k in facts if k == field or norm_text(k.replace("_", "")) == norm_text(field.replace("_", " ").replace(" ", ""))), None)
            if key is not None:
                actual, path = facts[key], ["facts", key]
            elif field in raw:
                actual, path = raw[field], [field]
            else:
                words = lambda x: {singular(w) for w in re.split(r"[^a-z]+", x.casefold()) if len(w) > 2 and w not in {"max", "min", "abs", "product"}}
                best = max(facts, key=lambda k: len(words(k) & words(field)), default=None)
                if best is not None and len(words(best) & words(field)) >= 2:
                    bindings.append({"condition": row.get("id"), "field": best, "evidence": [{"path": ["facts", best], "quote": str(facts[best])}]})
                continue        # honest: not stated under that field, so no value
            same = same_value(actual, row.get("value"), row.get("unit"))
            relation = ("equal" if same else "different") if op != "ne" else ("different" if same else "equal")
            values.append({"condition": row.get("id"), "actual": actual, "expected": row.get("value"), "relation": relation,
                           "path": path, "quote": str(actual)})
        out.append({"item": item["id"], "id": ctx["listing"]["id"], "sku": ctx["listing"].get("sku", ""),
                    "member": raw.get("aisle_name") == world.spec["aisle"], "preserved_qualifiers": True, "contradictions": [],
                    "evidence": [{"path": ["aisle_name"], "quote": raw.get("aisle_name", "")}], "values": values,
                    **({"bindings": bindings} if bindings else {})})
    return {"relations": out}


def scripted_for(world):
    base = single_responder(world, "honest")

    def respond(payload, proxy):
        if rlib.task_of(payload) == "single.relation":
            try:
                ctx = json.loads(payload["messages"][-1]["content"])
                return honest_relation(world, ctx)
            except Exception as exc:     # never hide: fall back to the team's responder and note it
                proxy.log[-1]["relation_fallback"] = repr(exc)[:120]
        out = base(payload, proxy)
        item = QUERY.get("item_id")
        if item and isinstance(out, dict):     # the real contract's own item id, never the scripted "1"
            if isinstance(out.get("coverage"), dict) and out["coverage"].get("item") == "1":
                out["coverage"]["item"] = item
            for row in out.get("searches", []) if isinstance(out.get("searches"), list) else []:
                if row.get("item") == "1":
                    row["item"] = item
        return out
    return respond


# ---------------------------------------------------------------- engine diagnostics (read-only wrappers)
DIAG = []
_orig_load = rlib.load


def _load(version):
    module = _orig_load(version)
    if rlib.VERSIONS[version][0] == "S0":
        cls, name = module.VerificationFSM, "compile_checked"
    else:
        cls, name = module.PrecisionProofs, "configure"
    original = getattr(cls, name)

    def wrapped(self, *a, **k):
        if name == "compile_checked":
            self.compile_error = None
            result = original(self, *a, **k)
            DIAG.append(("ok" if result else "False", copy.deepcopy(self.compile_error)))
            return result
        try:
            result = original(self, *a, **k)
            DIAG.append(("ok", None))
            return result
        except Exception as exc:
            DIAG.append((f"{type(exc).__name__}: {exc}", copy.deepcopy(getattr(self, "compile_diagnostic", None))))
            raise
    setattr(cls, name, wrapped)
    return module


rlib.load = _load


# ---------------------------------------------------------------- stages
SETS = {
    "raw": [],
    "S0.N1": ["empty_paths"],
    "S1.N1": ["int_order"],
    "S1.N2": (["int_order"], True),
    "S0.N2": ["empty_paths", "unit_literal"],
    "S1.N3": (["int_order", "budget_object"], True),
    "S0.N3": ["empty_paths", "unit_literal", "unit_rejoin"],
    "S0.N4": ["empty_paths", "unit_literal", "unit_rejoin", "self_order"],
    "S0.N5": ["empty_paths", "unit_literal", "unit_rejoin", "self_order", "drop_bad_decline_scope"],
    "S1.N4": (["int_order", "budget_object", "s1_tool_shapes"], True),
}


def run_stage(stage, versions):
    for version in versions:
        slot = rlib.VERSIONS[version][0]
        for task in rlib.GOALS:
            world0 = L.LiveWorld(task, search="complete")
            if stage == "control":
                r = rlib.run(version, task, rows=[], scripted=scripted_for(world0), world=world0, script_requests=True, trace=False)
                mix = {}
                for e in r.proxy.log:
                    mix[e["task"]] = mix.get(e["task"], 0) + 1
                print("=" * 10, "CONTROL", version, rlib.GOAL_NAME[task], json.dumps(rlib.summary(r), default=str)[:900])
                print("   call mix", json.dumps(mix), "total", len(r.proxy.log), "models", json.dumps([e["model"].split("/")[-1] for e in r.proxy.log]))
                continue
            names, cap = SETS[stage] if not isinstance(SETS[stage], tuple) else SETS[stage][0], (SETS[stage][1] if isinstance(SETS[stage], tuple) else False)
            allrows = rlib.recorded(slot, task)
            QUERY["q"] = world0.query
            QUERY.pop("item_id", None)
            QUERY["schemas"] = {t["function"]["name"]: t["function"]["parameters"].get("properties", {}) for t in world0.tools}
            plans = [("chain", allrows, "model", False)] + [(f"R{row['call']}", [row], "order", True) for row in allrows if MODE == "each"]
            for label, rows, select, relabel in plans:
                world = L.LiveWorld(task, search="complete")
                DIAG.clear()
                r = rlib.run(version, task, rows=list(rows), transform=make_transform(names, cap), scripted=scripted_for(world), world=world,
                             select=select, relabel=relabel)
                first = r.proxy.log[0] if r.proxy.log else {}
                s = rlib.summary(r)
                rej = []
                for attempt in r.attempts:
                    rej += [f"{a[0]}@{a[2]}:{a[3][:110]}" for a in attempt if a[0] != "result"][:2]
                row = rows[0]
                print(f"== {stage} {version} {rlib.GOAL_NAME[task]} {label}" + ("" if label == "chain" else f"({row['model'].split('/')[-1]},{row['response']['choices'][0]['finish_reason']}, model-relabelled)"))
                for e in r.proxy.log:
                    if e["task"] == "single.request":
                        print("     req", e["n"], e["model"].split("/")[-1], e["max_tokens"], e["source"], "rec=R%s" % e.get("recorded_call"), "same_user=%s" % e.get("same_user"), "finish=%s" % e.get("finish"), "norm=%s" % (e.get("norm") or [])[:3], "+%d" % max(0, len(e.get("norm") or []) - 3))
                print("     typed/blocked:", s["blocked"][:3], "| episode:", s["episode"])
                print("     compile rejections:", rej[:3])
                print("     diagnostics:", json.dumps(DIAG, default=str)[:600])
                print("     calls:", [(e["task"].split(".")[-1] if e["task"] else None, e["source"]) for e in r.proxy.log][:14], "n=", len(r.proxy.log))
                if r.world.calls:
                    print("     messages:", json.dumps([(m if isinstance(m, str) else m) for m in r.world.messages], default=str)[:700])
                    print("     replies:", json.dumps(r.world.replies, default=str)[:400])
                    tail = [(e.get("event"), e.get("reason") or e.get("outcome") or e.get("kind") or e.get("duty") or "") for e in r.events if e.get("event") not in {"inference", "context_budget"}]
                    print("     events:", json.dumps(tail[-40:], default=str)[:1500])
                    if __import__("os").environ.get("P2_FULL"):
                        for e in [e for e in r.events if e.get("event") not in {"inference", "context_budget", "environment", "action_outcome"}][-14:]:
                            print("       EV", json.dumps(e, default=str)[:900])
                print("     world:", s["world_calls"][:24], "orders:", s["orders"], "declines:", s["declines"], "verdict:", s["verdict"], "err:", s["error"])


MODE = "chain"
if __name__ == "__main__":
    stage = sys.argv[1]
    if stage.endswith(":each"):
        stage, MODE = stage[:-5], "each"
    versions = sys.argv[2:] or (["S0-v24"] if stage.startswith("S0") else ["S1-v21"] if stage.startswith("S1") else ["S0-v24", "S1-v21"])
    run_stage(stage, versions)
