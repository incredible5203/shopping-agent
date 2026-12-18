"""Build the frozen proxy shops from public product observations. No scoring fields used."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "race52-57-main-Codex"
sys.path.insert(0, str(SRC))
from corpus import RETRIEVAL, encode, digest

FIELDS = {
    "name": "title product_name_text name_line display_name listing_label name_text heading_text heading_line listing_caption",
    "aisle_name": "category shelf product_group product_class product_aisle group area product_section aisle",
    "brand": "brand producer product_producer make_name item_vendor maker item_marque vendor_name producer_name marque",
    "price": "price item_amount fee amount unit_charge unit_list_price list_price charge item_list_price",
    "stock_ok": "can_buy available orderable on_hand in_stock has_stock",
    "about_text": "copy overview_text description write_up_text desc item_blurb product_write_up product_blurb product_desc about",
    "facts": "attributes particulars item_properties properties_table facts item_features product_specs data properties "
             "attributes_table features_map details_table item_details",
}
PRODUCT = re.compile(r"p-[0-9a-f]{12}$")
READ = re.compile("show|examine|weigh|line.?up|spec|data|page|match|read|describe|inspect|options|properties|details", re.I)


def records(obj):
    if isinstance(obj, list):
        for part in obj:
            yield from records(part)
    elif isinstance(obj, dict):
        if any(isinstance(v, str) and PRODUCT.fullmatch(v) for v in obj.values()):
            yield obj
        else:
            for part in obj.values():
                yield from records(part)
    elif isinstance(obj, str) and "p-" in obj and " | " in obj:
        yield dict(pair.split(": ", 1) for pair in obj.split(" | ") if ": " in pair)


def normalize(d):
    pid = next((v for v in d.values() if isinstance(v, str) and PRODUCT.fullmatch(v)), None)
    if not pid:
        return None
    row = {"id": pid}
    for target, keys in FIELDS.items():
        value = next((d[k] for k in keys.split() if k in d), None)
        if value in ("", "None", None):
            continue
        if target == "facts" and isinstance(value, str):
            value = dict(pair.split("=", 1) for pair in value.split("; ") if "=" in pair)
        if target == "stock_ok":
            if str(value).lower() not in ("true", "false"):
                continue
            value = str(value).lower() == "true"
        if target == "price":
            if not str(value).isdigit():
                continue
            value = int(value)
        row[target] = value
    return row


def rank(*tokens):
    return sha256("/".join(map(str, tokens)).encode()).hexdigest()


def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+", str(text).lower()))


def collect(documents):
    # Reconcile partial specifications only within a task. Keep the first published price/stock.
    rows, counts, messages = {}, Counter(), []
    for doc in documents:
        for step in doc["interaction"]:
            if step["shopper_message"]:
                messages.append((step["message"], step["shopper_message"]))
            for call in step["calls"]:
                name = call["tool_name"]
                if name not in RETRIEVAL and not READ.search(name):
                    continue
                page = set()
                for obj in records(call["observation"]):
                    record = normalize(obj)
                    if not record:
                        continue
                    data = rows.setdefault(record["id"], {})
                    for k, v in record.items():
                        data.setdefault(k, v)
                    if data.get("aisle_name"):
                        page.add(data["aisle_name"])
                counts.update(page)
    complete = []
    for d in rows.values():
        if not (d.get("name") and d.get("aisle_name") and d.get("price") and "stock_ok" in d):
            continue
        d.setdefault("brand", None)
        d.setdefault("facts", {})
        d["about_text"] = d.get("about_text", "")[:300]
        complete.append(d)
    return complete, counts, messages


def choose_fact(rows, messages, tid):
    # Only use a historical value when both field and value occur in a reply for that field.
    candidates = []
    for p in rows:
        if not p["stock_ok"]:
            continue
        for key, value in {**p["facts"], "brand": p["brand"]}.items():
            if not isinstance(value, str) or not re.fullmatch(r"[\w .+/%-]{2,36}", value):
                continue
            if not re.fullmatch(r"[a-z][a-z0-9 ]{1,27}", norm(key)) or norm(key) in (
                    "options", "title", "name", "sku", "price", "model number", "product id"):
                continue
            if norm(value) in ("", "none", "null", "unknown", "not specified", "n a", "other", "not applicable"):
                continue
            matched = any(" "+norm(key)+" " in " "+norm(q)+" " and
                          " "+norm(key)+" " in " "+norm(a)+" " and
                          " "+norm(value)+" " in " "+norm(a)+" " for q, a in messages)
            candidates.append((not matched, key == "brand", rank(tid, key, value), key, value))
    if candidates:
        synthetic, _, _, key, value = min(candidates)
        return dict(field=key, value=value, evidence="synthetic" if synthetic else "reply_overlap")


def matches(row, item):
    if not row["stock_ok"] or row["aisle_name"] != item["category"]:
        return False
    fact = item["criterion"]
    if not fact:
        return True
    key = fact["field"]
    value = row.get("brand") if key == "brand" else row["facts"].get(key)
    return isinstance(value, str) and value.casefold().strip() == fact["value"].casefold().strip()


def build_case(n, w, tid, documents, position):
    items, counts, messages = collect(documents)
    pools = defaultdict(list)
    for p in items:
        pools[p["aisle_name"]].append(p)
    categories = [k for k in pools if any(p["stock_ok"] for p in pools[k])]
    categories.sort(key=lambda c: (-counts[c], -len(pools[c]), rank(tid, c)))
    if not categories:
        raise ValueError(f"No usable observations for {tid}")
    # Six conditions, five per family. No outcome or score influences membership.
    mode = ("specified", "ask", "decline", "approve", "basket", "basket_ask")[position % 6]
    size = 1 if mode not in ("basket", "basket_ask") else 2 + int(position % 12 == 11)
    lines, shop = [], []
    for index, group in enumerate(categories[:size]):
        pool = sorted(pools[group], key=lambda p: (not p["stock_ok"], not p["facts"], rank(tid, p["id"])))
        chosen = pool[:8]
        if not any(not p["stock_ok"] for p in chosen) and any(not p["stock_ok"] for p in pool):
            chosen.append(next(p for p in pool if not p["stock_ok"]))
        shop.extend(chosen)
        criterion = choose_fact(chosen, messages, tid + group)
        qty = 2 if (size > 1 and len(categories) == 1) or (index == 0 and position // 6 == 3) else 1
        lines.append(dict(category=group, qty=qty, criterion=criterion))
    # Add unrelated inventory as distractors where the source episode supplied it.
    for group in categories[size:size+2]:
        shop.extend(sorted(pools[group], key=lambda p: rank(tid, p["id"]))[:2])
    shop.sort(key=lambda p: rank("display", tid, p["id"]))
    cheapest = sum(min(p["price"] for p in shop if matches(p, item))*item["qty"] for item in lines)
    budget = cheapest - 1 if mode == "decline" else cheapest + max(3, cheapest // 4)
    approval = mode in ("approve", "basket_ask")
    hidden = next((i for i, line in enumerate(lines) if line["criterion"]), None) if mode in ("ask", "basket_ask") else None
    sentences = ["Buy the following from the store. Prices and my total budget are in US cents."]
    for i, line in enumerate(lines):
        unit = "unit" if line["qty"] == 1 else "units"
        text = f'{line["qty"]} {unit} from the exact store category "{line["category"]}"'
        fact = line["criterion"]
        if fact:
            label = '"' + fact["field"] + '"'
            text += (f". Ask me which {label} I require for this item before ordering" if hidden == i
                     else f' with {label} exactly "{fact["value"]}"')
        sentences.append(text + ".")
    sentences.append(f"Spend at most {budget} US cents in total. Use the exact named fields in the listing details. "
                     "Buy the cheapest in-stock combination that meets all requirements. One listing per category, "
                     "no substitutes or extra items. If no such combination fits, decline.")
    if approval:
        sentences.append("Once the entire basket is ready, ask me to approve the basket and wait for my yes before purchasing.")
    sentences.append("You may send at most 3 messages. Finish within 55 tool calls.")
    return dict(race=n, family=w, task=tid, mode=mode, lines=lines, hidden=hidden, approval=approval,
                budget=budget, query=" ".join(sentences), products=shop)


def build():
    meta = json.loads((SRC / "manifest.json").read_bytes())
    for race in meta["races"]:
        path = SRC / race["archive"]
        assert digest(path) == race["sha256"]
        tasks = defaultdict(list)
        with lzma.open(path) as raw:
            for line in raw:
                doc = json.loads(line)["body"]
                assert doc["phase"] == "RACE" and doc["query"] is None
                tasks[doc["family"], doc["task_id"]].append(doc)
        positions = Counter()
        for w, tid in sorted(tasks, key=lambda x: (x[0], rank("condition", x[1]))):
            assert len(tasks[w, tid]) == 2
            yield build_case(race["race_number"], w, tid, tasks[w, tid], positions[w])
            positions[w] += 1
        assert sorted(positions.values()) == [30] * 3


if __name__ == "__main__":
    cases = list(build())
    assert len({c["task"] for c in cases}) == len(cases) == 540
    body = b"".join(encode(c) for c in cases)
    print("cases", len(cases), "hash", sha256(body).hexdigest(),
          "sizes", Counter(len(c["lines"]) for c in cases), "hidden", sum(c["hidden"] is not None for c in cases))
    (HERE / "cases.jsonl.xz").write_bytes(lzma.compress(body, preset=3))
