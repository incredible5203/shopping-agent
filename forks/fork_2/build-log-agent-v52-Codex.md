# fork_2 v52 implementation

December 19, 2026 in Berlin · [Decision](update-plan-agent-v52-Codex-2026-12-19.md) · [Verification](analysis/v52-build/README.md) · [Earlier trials](analysis/v52-plan/README.md)

**U53 keeps a customer's explicit payment veto after the last mandatory price notice.** When no authorized work remains, it ends the attempted purchase through the existing decline tool. The scope is deliberately narrow. Other payment and cart failures still block release.

| Stage | Bytes | Effect |
|---|---:|---|
| Frozen v51 | 899,761 | Pinned control for the two edits. |
| Layout | 896,961 | Remove 2,800 spaces around 1,400 operators. Invert all positions and compare tokens, syntax and compiled logic. |
| A only | 898,297 | Recognize the buyer's veto and attach it to the same delivered notice. |
| B only | 897,595 | End a local refusal only with a matching marker, which B alone cannot create. |
| A+B | 898,931 | Rebuilding in reverse order produces the same file with 1,068 bytes available under 900,000. |

## Executed decisions

1. [`Interview.note_reply`](agent.py#L8891) checks the first and only permitted contact and one unconditional total declaration. It rejects ambiguous, failed, quoted or seller-supplied content on this route. It marks an attributable whole negative payment instruction or explicit self-payment statement, optionally following a simple preference. The text checks cover a limited grammar.
2. [`CartGate.tell_total`](agent.py#L11117) binds that message ordinal and step to the delivered bill and cart. It sets a payment hold and saves the notice. This route grants no payment or edit rights. Existing price ceilings, prior refusal and approval paths remain separate.
3. [`Loom.turns`](agent.py#L15817) inspects the local result after `answer_turn`. The automatic order path can omit `held_call`. Require a single proposed action, an exhausted message allowance, the same cart, total, unit and step, one completed unconditional duty, no pending operation and an unambiguous refusal action. Leave stock recovery, store rejection and the v51 approval-price check intact.

[The execution traces](analysis/v52-plan/routes-Codex.json) cover both paths. In each path the local stop continued through 18 altered controls. A alone needed 520 additional model requests and 50 more store actions in the [320-history comparison](analysis/v52-plan/stores-Codex.json). A+B improved 200 to 300 correct outcomes and kept 120 lawful purchases, 4,020 requests and 2,578 store actions. Twenty lawful conditional purchases still failed. Revert both edits together to frozen v51 and rerun the dependent checks if an individual capability regresses.

## Independent confirmation

[The new three-store experiment](analysis/v52-build/independent-Codex.json) introduced different goods, handling, taxes, customer wording and a nested tool argument. All 48 lawful purchases and all earlier correct declines were preserved. Forty-eight prohibited charges became declines. Twelve different self-payment instructions remained unsafe and twelve affordable purchases were still missed. The 672-history cart and payment study retained 156 prohibited payments and 24 prohibited cart changes. These panels have different purposes and frequencies.

[The audit](analysis/v52-build/audit-Codex.json) compares the checked distribution against the exact trial, current and archived gates, the decision commit and the independent shop. Its separate submission check must fail. No schema expansion, unit conversion, new approval inference, changed model configuration, provider request or submission is part of U53.
