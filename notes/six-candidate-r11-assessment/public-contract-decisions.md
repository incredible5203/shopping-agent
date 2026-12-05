# Cross-family contract decisions for the eleventh review

Status: assessment and next-update specification, not implemented repairs.
Targets are the six artifacts delivered at `7a65782`, unchanged by reviewer
commits `070438b` (Wesley) and `38cc63b` (Kevin).

[The read-only audit](public-contract-audit.json) binds all six source/artifact
pairs, six reviews, both published probe trees and the public reference files
to their exact bytes. [Its script](public_contract_audit.py) makes no model or
environment calls. Family assessments contain fresh agent executions; the
counterexample in this audit is a logical example, not another agent result.

## Search coverage and completion

**Confirmed contract mismatch and test coverage gap.** The recorded TF5/TF6
search/filter observations lack `total` and `complete`. The current synthetic
`tests/r3_tf6_world.py:75` explicitly adds both and labels itself a
declared-complete catalog. It is a valid test of that stronger interface,
but it cannot validate an incomplete top-k interface. Keep it and add a
separate realistic response-shape fixture. Do not edit the old observation to
make an existing test pass.

Kevin's scripts demonstrate specific objective, fallback and decline episodes
that stop early. Their exact small catalogs and scripted compilers are still
synthetic: they use public schemas and observation shapes, rather than replaying
the original hidden catalog or an official scorer. Some helpers omit
`returned` too; an exact-with-`returned` control must separate that omission
from absence of completeness. A favorable "buys" result is not automatically
a correct-purchase verdict.

The stronger claim that *every* such task in *every* top-k world must fail is
not established. An explicit finite requested set, an independently supported
global bound, or an actually exhaustive interface can establish enough scope
without these particular JSON key names. A merely exhausted list of planned
queries, a low returned count, repeated results, or a deadline cannot do so.
The audit's identical-observation/two-catalog example shows why: an unreturned
cheaper item changes the global optimum without changing the observation.

**Decision: preserve the requested comparison universe and fallback order.**

1. Separate eligibility, product membership, observed comparison, relevant
   inventory coverage and global optimality. Give each its own source scope
   and witness; the compiler's complete flag is not an environment witness.
2. Derive local-versus-global objective and fallback scope from the shopper's
   actual words. "Of these" can have a finite observed scope. Do not silently
   reinterpret an unqualified global cheapest or explicit non-domination
   instruction as "best among the items seen".
3. Use supported structured filters, larger legal `k`, alternate grounded
   queries, comparisons and actual pagination where available. Cache retrieved
   identity and revision to avoid spending the finishing reserve on repeats.
   These actions improve evidence; they do not themselves certify exhaustion.
4. A failure of an exact required preferred SKU can satisfy a SKU-scoped
   fallback condition. One failed SKU is not proof that its entire model/color
   tier is infeasible. Retain the actual request's distinction.
5. If a necessary universe remains unresolved, a bounded shopper question may
   seek a real scoped instruction or changed requirement when the world's
   interface and budget support it. An acknowledgement is not that instruction.
   Without a valid answer/certificate, keep the uncertainty and safe-stop;
   record this as an unsolved completion limitation.
6. Decline only with the request's actual no-fit proof or explicitly authorized
   bounded stopping rule. Do not infer universal no-fit from observed failures.

Kevin's proposal to finish the observed best basket, or decline after only
observed failures when a reserve is reached, is therefore **rejected as a
general replacement rule**. It is usable only where the actual request already
authorizes that finite scope. No future update may claim universal top-k
completion while preserving all unobservable global guarantees.

An empty query is not catalog enumeration: public
`src/search_engine/worlds.py:213-240` returns no hits when analysis yields no
terms. Keep a test for this behavior rather than relying on a synthetic world
that returns its whole catalog for `query:''`.

## Messages, membership and authority

The public TF6 message observation includes `{"sent":true}`. This establishes
delivery, not a shopper response. The public trace's separate shopper messages
must be considered when they are actually supplied to the agent; the agent
cannot access a hidden ledger or invent a missing response channel.

**Accepted:** separate three channels before semantic interpretation: actual
shopper text, delivery metadata, and tool/transport errors. A recognized text
field may coexist with harmless metadata. Preserve multiple actual shopper
texts as separate obligations, retain ambiguous payloads, and derive any nested
binding from the actual interface/observations. Do not recursively harvest all
strings or present an error JSON to the shopper as their own condition.

**Qualified:** requiring an extra listing-membership question for a named
kind is excessive when opened product evidence already supports the requested
identity. Improve the independently validated evidence route and respect
product-versus-SKU ownership. Do not infer membership from a requested label,
a title substring alone, prevalence, or a product-specific lookup. Where
membership genuinely remains unknown and no response channel exists, a stop
is correct; missing mandatory purchase approval is also not bypassed.

The raw public trajectories are **not successful reference policies**: TF5
and TF6 both record `correct:false`, including TF6 despite its completed order.
Use their interface shapes, not their actions or terminal status, as evidence
of correctness. `finished` says the session ended; it does not certify success.

## Error, retry and side-effect ownership

Public `docs/miner-guide.md:43-47` and validator tests establish that unknown
tools, invalid arguments and refused over-budget calls consume a step but do
not run. Public `subnet/validator/session_registry.py:339-391` establishes
replay of the identical action at the same step. A different action at the
same step is rejected; advancing to a new step can execute another action.

**Accepted with boundaries:** give transient transport failures bounded
deadline-aware backoff on the exact same envelope, independently of inference
timeouts. Preserve step sequence and stop if delivery remains unknown. Do not
retry permanent authentication/configuration errors or a runtime-quarantined
session as though they were transient. Count all real inference dispatches
against the existing cap, including failed attempts.

**Rejected as stated:** a purchase result containing an arbitrary `error` and
`finished:false` does not universally prove no effect. The documented
pre-execution refusal classes or an actual tool guarantee can prove a
definite non-order and allow local repair/reselection. A transport timeout,
partially applied business operation or arbitrary untyped error stays
effect-unknown until reconciled by a supported receipt/state query. Never
double-order merely because a synthetic fixture attached the word `error`.

## Monetary meaning and permissible normalization

**Accepted:** a registered single-source money question can accept a fresh,
unambiguous relation with the same literal amount and unit without requiring
the shopper to type `Replace`. Validate the complete operator, all operands,
strictness/direction, lower/equality conditions and residual siblings. A bare
Yes, a different unit/amount or an additional unrepresented condition cannot
clear that debt. A real changed instruction uses a separately scoped correction
or withdrawal and invalidates affected price/approval evidence.

**Qualified:** "around N" is not necessarily a hard upper bound; "I can
stretch a little" does not establish an exact maximum. Preserve target versus
hard relation, range endpoints and priority tradeoffs. If an exact cap is
necessary, ask for it within the real budget. No channel/budget can correctly
cause a safe-stop when an essential relation remains unknown. Do not describe
every such stop as a bug or silently turn an approximate target into a cap.

**Qualified:** lexical label normalization and safe optional-null defaults are
different from rewriting evidence. Permit only lossless structure repair;
required missing conditions remain debt. Product quantities, literal monetary
units and exact source quotes cannot be repaired by guesswork. Symbol/unit
equivalence needs current supplied evidence rather than a fixed currency table.

## Model, cost and candidate selection

No live paid call was authorized or made for this assessment. Served-model echo
format claims remain compatibility risks under hypothetical response variants,
not evidence that the actual configured provider has failed. Keep approved
model identities, non-thinking controls, billing suppression, fixed pins and
the two-Sonnet-dispatch cap. Do not weaken them to accommodate an unverified
alias. Prompt characters and synthetic clocks are useful measurements, but
not measured provider tokens, charged cost or live latency.

Kevin recommends M1 and Wesley recommends M0. These are development preferences,
not a race comparison. Retain all six requested specialized candidates and
repair the verified defects in each. Neither a primary nor an alternative is
promoted to the frozen family baseline by this review. Their different optional
strategies remain deliberate experimental treatments.
