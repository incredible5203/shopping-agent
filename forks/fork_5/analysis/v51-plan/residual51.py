"""Bind the source graph and repeat focused Race 60 transfer diagnoses on the frozen agent."""
from contextlib import redirect_stdout
import io
import json
import lzma
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / n) for n in ("v50", "v3-plan", "v38-plan")]
import pin50 as b

GROUPS = {
    "terminal mapping": "read_tools ask_brief reread_brief read_request terminal_signal closing_pair split_ends choice_pair ending_modes ending_args is_buy is_refuse ends_with unassigned_end can_refuse",
    "execution": "agent_main run first_moves offered call_reply parse_call reshape_call act dispatch_issue bare_finish place_order decline_now ending_gate finish end_episode",
    "authority": "explicit_duties read_limits keep_messages duties approval_step approval_due approval_barred gate_key gate_due gate order_signature gate_change note_seen delivered_answer contact_words pause_order keep_receipt report_steps told_total prove_duties invalidate_terms refresh_before_pay",
    "interview": "shopper_first ready_to_ask interview widen plan_lanes set_lanes next_question ask_next send spoken hear check_heard hear_answer take_heard settle settle_one give_up question_rounds msgs_free turn_open tail",
    "revision": "loose_lines take_note owner_of adopt_labels drop_need dropped_words add_need entry_item read_items needs_now stored_form told_about answered_label late_question revise_total",
    "shop": "judge_store opening_search search_note read_shape ask_shape paging more_pages pick_pages read_on price_sorted change_any carry_out search_first page_limits unspelled category_key key_table",
    "evidence": "rows_of record_of ident _fact_block states_value states_needs stated_fit property_conflict eligible_price value_fit buyable sold_out named_ids field_issue item_number",
    "cart": "cart_calls adding_calls note_cart order_view cart_ids basket_issue check_cart order_basket proven_basket prepare_cart note_offer_change reconsider_edit redecline_buy redecline_hold",
}


def graph(path):
    import observe3 as obs
    import related38
    control = dict(bytes=b.SIZE, sha256=b.SHA, build=json.loads((b.FORK / "agent_v50.json").read_bytes())["build_commit"])
    with patch.object(obs, "SOURCE", path.read_bytes()), patch.object(obs, "pin", lambda: control):
        result = obs.dependencies()
    assert len(result["functions"]) == 1138
    names = {n.split(".")[-1] for n in result["functions"]}
    groups = {k: " ".join(n for n in methods.split() if n in names) for k, methods in GROUPS.items()}
    with patch.object(related38, "FUNCTIONS", groups):
        table = related38.functions(result)
    return result, table


def symptoms(path):
    b.planning()
    import crosscheck_jasmine as prior
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = prior.Proxy
    stream = io.StringIO()
    with redirect_stdout(stream):
        items, pages = prior.sample()
        with patch.dict(sys.modules, {"src.agent.proxy_client": proxy}):
            ns = runpy.run_path(str(path))
            loom = ns["Loom"]
            prior.adaptive(loom, ns["Item"])
            for name, obs in pages.items():
                prior.browse(loom, name, obs)
            prior.values(loom, items)
    return stream.getvalue()


def main():
    assert b.source("agent_v50.py") == b.approved() == b.source("agent.py") == b.source("dist/agent.py")
    path = b.FORK / "agent_v50.py"
    deps, table = graph(path)
    text = symptoms(path)
    print("definitions, fields, grouped rows", len(deps["functions"]), len(deps["fields"]), len(table.splitlines())-1)
    print(text)
    if "--record" in sys.argv:
        (HERE / "related.csv").write_text(table)
        (HERE / "diagnostics.txt").write_text(text)
        (HERE / "dependencies.json.xz").write_bytes(lzma.compress(json.dumps(deps, sort_keys=True).encode()))
    assert table == (HERE / "related.csv").read_text()
    assert text == (HERE / "diagnostics.txt").read_text()
    assert deps == json.loads(lzma.decompress((HERE / "dependencies.json.xz").read_bytes()))


if __name__ == "__main__":
    main()
