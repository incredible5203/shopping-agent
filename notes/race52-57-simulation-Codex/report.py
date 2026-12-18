"""Render the final race table and the key interpretation checks from verified records."""
import csv
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LABELS = {"f2v40":"fork_2 v40", "f4v20":"fork_4 v20", "f5v5":"fork_5 v5"}
HEADER = ["Race", *LABELS.values(), "Highest historical raw score", "Official winner and raw score"]


def result(s):
    return f"{s['passed']}/{s['n']} ({s['percent']:.2f}%)"


def render(report):
    csv_text = io.StringIO(newline="")
    writer = csv.writer(csv_text, lineterminator="\n")
    writer.writerow(["race", "n_per_agent", *[name + unit for name in LABELS.values()
                                              for unit in (" simulated passes", " simulated %")],
                     "historical raw leaders", "highest raw %", "official winner", "winner raw %",
                     "historical field", "race URL"])
    text = ["# Paid simulation results for races 52–57", "",
            "18 December 2026 · [Method and limitations](README-Codex.md) · [CSV](scores-Codex.csv) · "
            "[Full metrics](results-Codex.json)", "",
            "Each agent ran the same 90 local tasks per race. The historical columns refer to the original "
            "competition. The original prompts and grader were unavailable, so these columns have different "
            "tests and cannot be subtracted to measure improvement.", "",
            "| " + " | ".join(HEADER) + " |", "|---|---:|---:|---:|---|---|"]
    for n, group in report["by_race"].items():
        h, sims = group["historical"], group["simulation"]
        names = ", ".join(f"[{name}]({url})" for name, url in sorted(h["raw_leaders"].items()))
        writer.writerow([n, 90, *[x for label in LABELS for x in
                                   (sims[label]["passed"], f"{sims[label]['percent']:.2f}")],
                         " / ".join(sorted(h["raw_leaders"])), f"{h['raw_percent']:.2f}", h["official_winner"],
                         f"{h['winner_raw_percent']:.2f}", h["entries"], h["race_url"]])
        text.append("| " + " | ".join([
            f"[{n}]({h['race_url']})", *[result(sims[label]) for label in LABELS],
            f"{names} {h['raw_percent']:.2f}%", f"{h['official_winner']} {h['winner_raw_percent']:.2f}%"]) + " |")
    text.append("| Total | " + " | ".join(result(report["by_agent"][s]) for s in LABELS) + " | — | — |")
    text += ["", "## Contract wording and task conditions", "",
             "All 18 initial runs are retained. The two terminal descriptions were varied after the pilot "
             "identified an early stop. Within each race 45 tasks use each wording. Different tasks populate "
             "the two groups. Each mode contributes 90 tasks across all six races.", "",
             "| Condition | " + " | ".join(LABELS.values()) + " |", "|---|---:|---:|---:|"]
    for key in ("by_wording", "by_mode"):
        for name, values in report[key].items():
            text.append(f"| {name} | " + " | ".join(result(values[s]) for s in LABELS) + " |")
    f5 = [report["by_wording"][w]["f5v5"] for w in ("observed","plain")]
    text += ["", f"fork_5 v5 ended without a store action on {f5[0]['no_shop_action']} of the 270 tasks with "
             f"the observed wording and {f5[1]['no_shop_action']} of the 270 with plain wording. The "
             "[offline role check](test_panel.py) holds the two inferred roles fixed. The frozen agent rejects "
             "both observed descriptions and accepts both short descriptions in that check.", "",
             "## Execution and charges", "",
             "| Agent | Correct orders | Correct declines | No shop action | Model calls | USD |",
             "|---|---:|---:|---:|---:|---:|"]
    for label, name in LABELS.items():
        a = report["by_agent"][label]
        v = a["verdicts"]
        text.append(f"| {name} | {v.get('correct_order',0)} | {v.get('correct_decline',0)} | "
                    f"{a['no_shop_action']} | {a['requests']:,} | {float(a['usd']):.9f} |")
    text += ["", "## Reasons for zero credit", "",
             "One primary reason per episode in grading order. Missing approval and a missing required "
             "question are checked before the product match on submitted orders. A false decline means "
             "a qualifying basket was available within the simulated budget.", "",
             "| Reason | " + " | ".join(LABELS.values()) + " |", "|---|---:|---:|---:|"]
    for reason in report["overall"]["verdicts"]:
        if not reason.startswith("correct_"):
            text.append("| " + reason.replace("_", " ") + " | " +
                        " | ".join(str(report["by_agent"][s]["verdicts"].get(reason, 0)) for s in LABELS) + " |")
    text += ["", "The one missing-approval result was fork_2 v40 on race 57 simulation `t-f7b4fecadf`. "
             "The shopper had approved the cart. The agent removed and restored one identical line before "
             "checkout. The simulator invalidates approval on every cart mutation and required a fresh yes. "
             "This is a local grading choice. No real purchase took place.", ""]
    totals = report["overall"]
    text += ["", f"The {totals['n']:,} runs used {totals['requests']:,} model requests. The combined charge "
             f"was ${float(totals['usd']):.9f} within the $80 authorization. The ledger contains "
             f"{totals['non_200']} requests without HTTP 200 and {totals['without_reported_cost']} without "
             "reported cost. The score includes every assignment. There were no second attempts at a task.",
             "", "## Verification", "",
             "The [offline audit](audit.py) reconciles the two billing logs with the episode charges, checks the "
             "agent hashes, and replays every recorded tool action against the frozen fixtures. The compact "
             "[evidence](evidence.json.xz) retains no provider key or model response text.", ""]
    return {"scores-Codex.csv": csv_text.getvalue(), "results-Codex.md": "\n".join(text)}


if __name__ == "__main__":
    for name, text in render(json.loads((HERE / "results-Codex.json").read_bytes())).items():
        file = HERE / name
        if "--check" in sys.argv:
            assert text.encode() == file.read_bytes()
        else:
            file.write_bytes(text.encode())
