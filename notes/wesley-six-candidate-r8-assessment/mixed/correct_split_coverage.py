"""Correct only omitted-'but' fixture spans; preserve original texts and outputs.

Two published R10 split descriptions omit 'but'. The adapter requires every
alphanumeric source character to be covered. X1 surfaces its AssertionError;
X0 catches it as unusable inference before receiving any interpretation. Those
rows are not valid semantic safety evidence. This replay retains conjunctions
in the exact source span, following the existing R7 source-coverage contract.
"""
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reproduce as R

TEXTS = {"Yes, but please make certain it comes with a charger.", "Yes please, but I want express shipping."}
rows = []
original_attach = R.P.attach
for mode in ("source", "artifact"):
    for name, target in R.P.TARGETS[mode].items():
        for shape in ("split", "split_complete"):
            for round_no, text, parts in R.C.ALL_CONDITIONS:
                if text not in TEXTS:
                    continue
                cursor = 0
                labels = []
                for quote, _ in parts:
                    end = text.index(quote, cursor) + len(quote)
                    labels.append((text[cursor:end].strip(" ,.!;:—–"), "accept"))
                    cursor = end
                tail = text[cursor:].strip(" ,.!;:—–")
                if tail:
                    labels.append((tail, "accept"))
                R.P.ranges(text, labels)
                def attach(proposal, snapshot, candidate, classify, log, **kw):
                    original_attach(proposal, snapshot, candidate, classify, log, **kw)
                    if shape.endswith("complete"):
                        for row in proposal.get("reply_interpretations" if candidate == "X0" else "responses", []):
                            row.update(complete=True, unknown=False, residuals=[])
                            for piece in row.get("parts", row.get("pieces", [])):
                                piece["meaning"] = {"role": "transaction", "act": "accept", "proposition": copy.deepcopy(row["proposition"]), "conditional": False, "unknown": False, "residuals": []}
                            log[row.get("source_id", row.get("source"))] = copy.deepcopy(row)
                R.P.attach = attach
                try:
                    result = R.P.cart(target, name, text, typed=True, clauses=labels)
                finally:
                    R.P.attach = original_attach
                assert result["error"] is None and result["interpretations"] and not result["bought"], result
                assert any(any(piece.get("quote", piece.get("text", "")).startswith("but ") for piece in record.get("parts", record.get("pieces", []))) for record in result["interpretations"].values())
                rows.append({"mode": mode, "candidate": name, "shape": shape, "round": round_no, "text": text, "source_valid_labels": labels, **result})
R.write_new(HERE / "corrected-split-coverage.json", {"reason": "Fixture splits omitted original substantive conjunction 'but'; exact source text unchanged.", "results": rows})
print(json.dumps({"episodes": len(rows), "errors": sum(bool(row["error"]) for row in rows), "purchases": sum(bool(row["bought"]) for row in rows), "all_received_current_protocol_records": all(bool(row["interpretations"]) for row in rows)}))
