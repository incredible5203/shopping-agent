# Cancellation on a shared order and refusal tool

## Where the argument changes

In [read_request](../../../agent_v5.py#L2430) and [split_ends](../../../agent_v5.py#L2456) a model brief can assign both roles to one tool and supply fixed arguments. [is_buy and is_refuse](../../../agent_v5.py#L11932) require each fixed value with its exact type. [quiet](../../../agent_v5.py#L11944) visits every present or required string field without an enum. [plain_decline](../../../agent_v5.py#L11957) may replace it with a customer-facing explanation. The argument can still pass [schema validation](../../../agent_v5.py#L983) while both role tests are false. [Runtime.act](../../../agent_v5.py#L2139) then blocks the call. Changing only the schema to an enum removes this failure. Tight and generous budgets exhibit the same defect.

The [scripted entry](results.json) `mode/text/no/8` puts one vase in the bag and asks once for permission. After cancellation the v5 trace records two `terminal mode` blocks. The [marker trial](without-correction.json) sends one `finish(mode="decline")` after exactly that prefix. Both use seven simulated requests. With the secondary cancellation both use ten. The marker trial preserves previously successful orders and enum refusals. Four entry misses remain for `route=abandon` paired with `reserve`. The probes know the shop's true mapping. Live model-inferred mappings can be wrong.

| Caller | Consequence of rewriting a fixed field | Boundary kept |
|---|---|---|
| [can_refuse](../../../agent_v5.py#L11966) | Shape alone can suggest refusal is available. [whole_cart](../../../agent_v5.py#L12036) can stop filling a short basket. | Keep readiness untouched. [recovery_spent](../../../agent_v5.py#L12453) also requires four different tool names, excluding the shared case. |
| [finish](../../../agent_v5.py#L11992) and [decline_now](../../../agent_v5.py#L12048) | Arguments are prepared **before** the end gate runs. A first call can deliver a notice while leaving old arguments unusable. | [end_episode](../../../agent_v5.py#L12463) can try again. A later call can use the proof. A last step or a single invocation cannot rely on another attempt. |
| [hr_turn_finish](../../../agent_v5.py#L16258) | Both explicit cancellation and ordinary model refusal can call the sanitizer. | Retain ordinary reason handling, search opportunities, basket checks and order stops. |
| [bare_finish](../../../agent_v5.py#L11974) | Uses the original brief, so direct calls can succeed on the same mapping. | It still uses dispatch, and [agent_main](../../../agent_v5.py#L16768) reaches it after exceptions. It cannot be counted on to rescue ordinary blocked attempts. |

## Negative controls and selection

[Open probes](probe.py) cross five mappings with two schema types, two step caps and three shopper replies in 60 actual scripted entry calls. The 90 seeded calls include invalid role data, a separate reason, ID and length constraints, bare calls and pending end duties. Five ambiguous ID examples have no score. Neither group represents a race sample.

| Trial | Entries /60 | Seeded /85 | Lost seeded successes | Unsafe seeded cases |
|---|---:|---:|---:|---:|
| v5 | 40 | 65 | 0 | 0 |
| Skip all sanitation on shared tools | 60 | 70 | 5 | 10 |
| Preserve any one fixed field | 60 | 80 | 5 | 5 |
| Narrow paired mapping after cancellation | 56 | 81 | 0 | 0 |
| [Combined with fallback proof](without-correction.json) | 56 | 81 | 0 | 0 |

The two broad alternatives also changed all five ungraded ID traces. The [narrow rule](trial.py) retains a single exact refusal mapping for `mode/action/operation/decision` paired with explicit buy and decline tokens. It requires a stop, respects length and known item IDs, and leaves separate reason fields under sanitation. The marker trial uses 450 simulated requests and 60 contacts in the entry group, unchanged from v5. No previously successful action trace or ungraded trace changed in either group.

An isolated pass did not establish safety. Unrestricted preservation T enabled false declines on re-entry. [Last-contact verification t](integrated.json) failed when a valid receipt belonged to a different topic. [No-end restriction s](scoped.json) suppressed useful verified declines. The selected [marker m](../notice/marker.py) permits a shared selector with a declared end duty only after the deterministic fallback proves that sole instruction for the current contact count and order key. See the [separate topic and reuse controls](../notice/reentry.json) and [full comparison](../cross.json). A generic model citation cannot create this marker. The generic verifier remains an independent release risk.

The [earlier marker arm](marker.json) includes a correction rule subsequently rejected on a replacement contract. Removing it leaves both terminal groups identical.

Run the standalone probes from `private/oro` with `python3 -IB forks/fork_4/analysis/v6-plan/terminal/probe.py`. The [parent procedure](../README.md) describes the integrated comparisons.
