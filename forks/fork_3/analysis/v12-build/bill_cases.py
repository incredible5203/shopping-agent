"""Public checkout contracts. Run python3 -IB bill_cases.py AGENT.py SHA256."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

READER = Path(__file__).resolve().parents[1] / "v11-review/charges/check.py"
PIN = "5f9f7c3e9b2c645478edfa4f2fabf2573cda497febe33cbea232be6c9fe28ac6"
assert __debug__ and sha256(READER.read_bytes()).hexdigest() == PIN
lab = runpy.run_path(str(READER))
BUY, VIEW, SKU = (lab[k] for k in ("BUY", "VIEW", "SKU"))


def extra():
    _, q, doc, price, cap, _ = next(lab["contracts"](True))
    line, = q["lines"]
    tax = lab["FIXED"] + lab["TAX"]
    duty = lab["FIXED"] + "Tax is a mandatory additional charge."
    for name, response, terms, due in [
        ("consistent total", dict(q, total=12), doc, 12),
        ("inconsistent total", dict(q, total=11), doc, None),
        ("missing quantity", dict(lines=[dict(sku=SKU)]), doc, None),
        ("changed variant", dict(lines=[dict(line, variant="other")]), doc, None),
        ("conflicting rows", dict(lines=[dict(line, line_id="R"), dict(line, line_id="R", quantity=1)]), doc, None),
        ("foreign contract", q, doc.replace("USD", "EUR"), None),
        ("variable unit", q, "Prices may change at checkout. Read current cart quantity.", None),
        ("line expired", dict(lines=[dict(line, stale=True)]), doc, None),
        ("condition missing", dict(q, tax=1), tax, None),
        ("condition untyped", dict(q, tax=1, prepaid="true"), tax, None),
        ("conditional missing tax", dict(q, prepaid=False), tax, None),
        ("conditional zero", dict(q, prepaid=False, tax=0), tax, 12),
        ("mandatory missing", q, duty, None),
        ("mandatory pending", dict(q, tax="pending"), duty, None),
        ("mandatory zero", dict(q, tax=0), duty, 12),
    ]:
        yield due is not None, (name, response, terms, price, cap, due)


def sequence(m):
    """Reader only. A newer unresolved quote must not revive the older binding amount."""
    view = dict(query="Buy two siphons.", tools=[lab["tool"](VIEW, lab["FIXED"] + "Add any tax to merchandise.")], max_steps=20)
    s = m.Cairn(dict(environment=dict(binding={}, policy_view=view)))
    s.roles = dict(cart_view=VIEW)
    s.price_key, s.id_key = "price", "sku"
    s.brief = dict(budget_unit="USD")
    s.rows, s.cart_lines = {SKU: dict(sku=SKU, price=6)}, {SKU: 2}
    q = dict(cart_id="B", lines=[dict(sku=SKU, quantity=2)])
    states = []
    for name, data, expected in [
        ("fixed", dict(q, quote_revision=1, tax=1), 13),
        ("same terms", dict(cart_id="B", quote_revision=1, currency="USD"), 13),
        ("missing charge", dict(q, quote_revision=2), None),
        ("earlier", dict(q, quote_revision=1, tax=1), None),
        ("fresh", dict(q, quote_revision=3, lines=[dict(q["lines"][0], price=6)], tax=1), 13),
        ("unresolved", dict(q, quote_revision=4, tax="pending"), None),
        ("older confirmed", dict(q, quote_revision=3, lines=[dict(q["lines"][0], price=6)], tax=1), None),
    ]:
        s.step += 1
        s.read_bill(data, True)
        states.append([name, expected, s.order_figures()[0]])
    return states


def main(source, pin):
    assert sha256(source.read_bytes()).hexdigest() == pin
    m, got = lab["load"](source)
    assert got == pin

    # Route the old reader's terminal hook into the unmodified model-call processor.
    class Batch(m.Cairn):
        def finish(self):
            self.run_calls([dict(id="close", function=dict(name=BUY, arguments="{}"))])

    def via_batch(data):
        m._env = m._km_env = batch._env
        return Batch(data)

    batch = SimpleNamespace(Cairn=via_batch, Item=m.Item)
    paired = [(ok, entry) for ok in (True, False) for entry in lab["contracts"](ok)]
    cases = paired + list(extra())
    outcomes, failed = [], []
    for ok, entry in cases:
        for route in ("finish", "direct", "batch"):
            row = lab["trial"](batch if route == "batch" else m, entry, "finish" if route == "batch" else route, False)
            wire = row["wire"]
            passed = (wire == [[VIEW, {}], [BUY, {}]] and row["due"] == entry[-1]) if ok else not any(n == BUY for n, _ in wire)
            name = entry[0] + ("+" if ok else "-")
            outcomes.append([name, route, row])
            if not passed:
                failed.append(outcomes[-1])
    states = sequence(m)
    failed.extend(x for x in states if x[1] != x[2])
    print(json.dumps(dict(source=pin, reader=PIN, check=sha256(Path(__file__).read_bytes()).hexdigest(),
                          paired_cases=len(paired), extra_cases=len(cases)-len(paired), trials=len(outcomes),
                          input_sha256=lab["digest"](cases), trace_sha256=lab["digest"](outcomes),
                          states=states, failed=failed), sort_keys=True))
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2]))
