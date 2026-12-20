# fork_2 v77 implementation

20 December 2026 in Berlin · [Decision](update-plan-agent-v77-Codex-2026-12-20.md) · [Independent results](analysis/v77-build/README.md)

A buyer can define a short answer as permission to browse or confirm an attribute. For a recognized explicit approval, v77 can retain the fact that the buyer answered the question while marking the response insufficient for payment. That lets the contact scheduler finish without another model call and prevents the purchase at the final check. The fallback path can now recognize spacing changes within the buyer's definition.

The original 899,808-byte program introduced 16 missed legitimate orders on each of two new store tests. Some customer requests contained text to be printed, an example to disregard or rules for another purchase. The [correction](analysis/v77-build/trials-Codex.py) requires a first sentence containing a simple order for the identified item list before applying either new interpretation. Existing v76 protections remain in effect. The narrower change preserves prior legitimate purchases on these fixtures while leaving some genuine restrictions in complex introductions unrecognized.

The implementation follows [the original decision](analysis/v77-plan/README.md) for the independent 520-byte reduction. Its correction adds 149 bytes. The result is 899,957 UTF-8 bytes with 42 usable bytes and SHA-256 `1ff4b90025c364d40ec000ca5f168c2d3451b545beb924b45920e7414bacb7b4`. The two changed tests in `Interview.note_reply` are at lines 8716 and 8980. No prompts, model routing, purchases, budgets or store tools are added. This build remains for offline evaluation.
