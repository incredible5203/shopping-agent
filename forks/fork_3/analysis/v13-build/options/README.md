# Independent effects in terminal proposals

[Builder](../options.py) · [Behavioral checks](check.py) · [V12 evidence](../../v12-review/options/README.md)

The [integrated result](../out/options.json) passed all 114 route and 45 context checks. [Independent follow-up](../independent/README.md) expanded the supported descriptions to include rewards enrollment, text alerts, explicit sharing with a recipient, recurring digests and a documented reverse newsletter switch. Intent still needs to match the requested service. An unfamiliar service can pass through unchanged if the field and its description do not identify it as an extra.

A typed checkout or decline can also request a separate service. The operation classifier alone cannot establish consent for that service. The new reader uses an explicit request or an attributable shopper reply for supported promotional email and gift wrapping options. It retains the original proposal, resolves a copy and validates its operation against the schema again. Approval identity binds the original proposal and the resulting action when they differ. A change in the supplied option invalidates the signed proposal even if the neutral action would be unchanged. The final dispatch recomputes the permitted effect, leaving caller data and retry envelopes intact.

This policy has limited language coverage. It can neutralize an unrequested Boolean choice where the positive meaning is clear. It withholds ambiguous effects, including an unresolved charge or unclear polarity, instead of inferring the price or suggesting consent from the main order. A clean existing false option can survive an advertised fee. An explicitly requested positive on a fee-bearing option still requires separate payable evidence and is withheld by this implementation. Unknown services, free-text specifications, conditional requests and arbitrary schema variants are open review areas. The mock records transmitted arguments only.

## How to read the check

Run from `private/oro` after preparing the isolated candidate.

```bash
B=forks/fork_3/analysis/v13-build
python3 -IB "$B/options/check.py" "$candidate"
```

The check reuses the five unedited legacy readers and the previously recorded public scenarios. It requires the complete integrated build, since A handles independent effects and C handles unsupported closure. It returns nonzero for unapproved options, changes outside the adjudicated legacy cases, or deviations from any of the new expectations.

* **Historical exact actions.** Keep the original result for all 280 cases. The expected 23 raw differences comprise 12 premature declines now withheld, ten explicit closes with the extra set false, and one explicit dedicated cancellation where the old reader expects silence. The ten include the cancellation on a combined endpoint. Four of the twelve pending probes previously sent a positive extra. These four and the ten authorized closes account for all fourteen v12 positives. The latter must preserve the operation, step, reference and other fields. A hold here establishes the absence of an unsupported terminal call. A longer episode may still have work to do.
* **114 route controls.** Reuse the public inputs and separate expected action from option state. Preserve requested positives and neutral false responses. Reject missing required values or selectors. Keep the 18 changed-proposal cases blocked without silently closing. Four classifier counterexamples guard against forcing every Boolean false.
* **45 neighboring controls.** Cross three dispatch routes with fifteen variations in wording, recipient, reversal, withdrawal, fee location, explicit free service, lack of a neutral choice and unrelated fields. An early integration test correctly blocked an unverified wrapping charge described only by the tool. Automatic finish then sent an unsupported decline. The order path now returns before fallback when an otherwise valid proposed operation cannot settle the extra.
