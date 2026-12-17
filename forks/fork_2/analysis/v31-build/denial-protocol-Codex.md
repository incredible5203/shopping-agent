# Independent v31 refusal checks

December 17, 2026. Compare the [v30 freeze](../../agent_v30.py), 896,335 UTF-8 bytes at `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`, with the installed working and distribution files required to match the [DPT pin](../v31-plan/sources-Codex.json) `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. Use a scratch DPT copy for development only. No live calls, deployment, historical reply reuse or changes to the earlier oracles.

## Competing explanations

A new refusal may fail when [the reader](../../agent_v30.py#L8623) sees an open order. A later turn, cart replacement or final dispatch could independently lose the restriction. Use a new two-listing store. Record each response's delivery, scope and cancellation, then the state after the cart operation and the final store receipt. Charge authorization, permitted writes and requested quantity come from the shopper script. Removing D from DPT and applying D alone separate the new refusal from amount and property effects.

## Controls and rejection conditions

- Cross new and preloaded carts with explicit checkout and automatic finish. On replacement, verify that the first line is removed and the new line is present exactly once. No checkout may reach the store after a prohibition. Cancellation must prevent even the proposed edit. A clear later permission must allow purchase after the grant.
- Exercise spacing, punctuation, supported wrappers, earlier permission, cancellation, delivery errors, literal text, attribution and a later independent customer instruction. Record failures where the language, envelope or conversation context falls outside D. Do not silently drop unsupported controls.
- Compare a deliberately overbroad reading with an edit-blocking mutant. The panel must catch a loss on literal text and on a permitted cart edit. Record all changed outcomes and every lost success. Any new prohibited write or charge, changed protected receipt, missing requested edit, unresolved terminal action, extra contact, extra step or added inference spend on a protected trace calls for review. Preserve the existing successes even when another route improves.
- Use only the local store and scripted responses. Count actual contacts, shop actions, inference attempts, price and receipt. Require every execution to terminate within the declared budget. These controlled continuations cannot predict model behavior in a live store.
