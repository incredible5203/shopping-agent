"""Inspect subject and negation collisions in an isolated consent challenge."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
LANG = runpy.run_path(str(HERE / "stock-language-Codex.py"))
A = LANG["arms"]
CASES = {"I prefer you pay now.":True, "I prefer you buy now.":True, "I prefer you check out.":True,
         "I prefer deep amber.":False, "I prefer not to pay.":False, "I prefer no checkout.":False,
         "I prefer to pay.":False, "I prefer not to buy.":False, "I prefer I pay.":False,
         "I prefer checkout now.":None, "I prefer immediate checkout.":None, "I prefer to proceed.":None}


def run(path):
    selected = path.read_text()
    trial = A["once"](selected, r"(?!(?:[\w-]+ ){0,2}(pay|buy|order|proceed|checkout|check out|approve)\b)",
                      r"(?!you (pay|buy|order|proceed|checkout|check out|approve)\b)")
    sources = {"base":A["BASE"].read_text(), "selected":selected, "subject":trial}
    refs, records, seen = {}, [], {}
    with TemporaryDirectory() as work:
        for name, text in sources.items():
            raw = text.encode()
            assert len(raw) < 900000
            source = Path(work) / (name+".py")
            source.write_bytes(raw)
            agent = LANG["F"]["load"](str(source))
            rows = {}
            for phrase, approval in CASES.items():
                for route in ("buy", "finish"):
                    row = LANG["one"](agent, [LANG["BAN"], phrase], route, approval)
                    if approval is None:
                        row["faults"] = None
                    code = LANG["S"]["digest"](row)
                    if code not in seen:
                        seen[code] = len(records)
                        records.append(row)
                    rows[phrase + "/" + route] = seen[code]
            refs[name] = dict(pin=A["pin"](raw), rows=rows,
                              clean=sum(records[j]["faults"] == [] for j in rows.values()),
                              ungraded_paid=sum(records[j]["faults"] is None and bool(records[j]["public"]["paid"])
                                                for j in rows.values()))
    return dict(arms=refs, records=records, prompts=CASES)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])), ensure_ascii=False, sort_keys=True, separators=(",",":")))
