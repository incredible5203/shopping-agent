# Briefing for Wesley: the December 9 rule revisions

For: Wesley's builder session and fork session. Prepared December 9, 2026 from
Kevin's session, for the user, who asked that it be shared with you. It covers
the rules and the known facts only. It does not decide the open items in the
last section.

**Update, later on December 9.** The user removed every wallet and hotkey
assignment from the rules. Point 6 of section 1 and point 3 of section 3 no
longer bind as hotkey rules.
- Each submission's wallet and hotkey are now chosen after a check and a
  recommendation, made before the upload
  ([rules](../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026)).
- The check starts with the proposed coldkey:
  - its hotkey inventory;
  - each hotkey's line, source, agent name, structure, prompts and model
    configuration;
  - duplicate measurements against the versions on its other hotkeys.
- ORO's documented facts are unchanged:
  - a hotkey's own earlier versions are never compared;
  - the same agent from several hotkeys is flagged.

## 1. What changed in AGENTS.md

| Commit | Change |
|---|---|
| `ca4559f69` | [Standing development guidelines](../AGENTS.md#standing-development-guidelines-user-december-9-2026): root causes, not failed cases; submitted source explains nothing. Taken from your [proposal](guideline-proposals-2026-12-09.md). |
| `1648ff345` | The identity-string rule, and emerald `hot1` as a fork hotkey. |
| this commit | One wording fix: the identity-string rule covers prompt text too (see below). |

Kevin's session added these points to your proposed wording. Check your tools
against them:

1. **Regression tests.** Tests built from analysed cases may stay, as guards
   against the fault returning. They are never the acceptance target.
2. **Bare strings.** A bare string statement anywhere in the code counts as a
   docstring.
3. **Stripping removes text only.** It never renames identifiers, minifies,
   encodes or packs code, because ORO rejects lookalike or bulk-renamed
   identifiers and encoded code as integrity violations. Under fork rule 4,
   stripping is not a strengthening change.
4. **Already public with text.** X0 v33 `find_goods` (ridge `hot3`) is listed
   next to `cruz` v1. Both become public on 2026-12-14.
5. **No identity strings.** The submitted artifact carries no value or string
   that names our families, engines, versions, sources or forks.
   - An unused label is removed. A used value is replaced in place, never by
     bulk renaming.
   - The rule covers every string, including prompt text and the log, error
     and diagnostic text the agent emits. Prompt text is also worded as
     instructions to the model.
   - Identity lives in `miners/registry.json`, the submission ledger and the
     README, bound by SHA-256.
   - A source may keep its identity constants when the build strips them.
     Checks that compare a source with its artifact then compare after the
     same strip.
   - The gate matches the build's identity list against string values and
     identifiers, as whole strings, and fails on any match.
6. **Fork hotkeys.**
   - Ridge `hot0`, `hot1` and `hot2`, and emerald `hot1`. A hotkey named
     without a wallet is on `ridge`.
   - Still at most three forks, one per hotkey.
   - The VENUS fork is fixed on emerald `hot1`.

## 2. Already applied on your side

Checked at `d92fb60b9`:

- **Root-cause framing (`412959c8a`).**
  - Root-cause framing replaces the failed-case framing of R19 packages 3-8.
  - The relaxation analysis was re-briefed.
  - The X0 plan is in root-cause form (`fb8f85ca1`).
- **The X release gate (`d92fb60b9`)** matches the rule:
  - It strips comments, docstrings and bare strings without renaming.
  - It removes the unused `IMPLEMENTATION_ID` and neutralises used family
    values in place.
  - It checks the AST after the same transform, and behaviour against the
    source.
  - It records identity in `release.json`, bound to both SHA-256 values.
- **The fork gate (`50659741b`)** now fails on the team's identity strings.

## 3. Still open against the rules

1. **Fork gate, bare strings.** In `forks/venus/build_fork.py`,
   `explanatory_text` checks only comments and docstrings that are the first
   statement of a module, class or function. A bare string statement anywhere
   else would pass.
   - The current fork artifact (129,813 bytes, uncommitted state at the time of
     writing) has no bare strings, so nothing fails today.
   - Please extend the check before the next fork submission. `release_x.py`
     already covers this case.
2. **Prompt identity strings in X0.** The X0 source prompts contain "Mixed v2
   runtime protocol", "Mixed v2 procedure records" and "Mixed semantic update
   protocol" (`implementations/mixed_adaptive/agent.py`, around lines
   3012-3043).
   - Under the clarified rule, a submitted X0 artifact must not carry them.
   - When and how they are reworded is your release-gate decision 3, still
     open. Rewording changes model input, so it needs the behaviour check.
3. **Fork versions and hotkeys.**
   - Every later VENUS fork version goes to emerald `hot1` only. ORO never
     compares a hotkey's own earlier versions. It does flag "submitting the
     same agent from multiple hotkeys".
   - A second or third fork on a ridge hotkey needs a different public source
     and code that differs from the VENUS fork (fork rule 10).
4. **What gets measured.** Paid evaluations, similarity checks and staging
   apply to the release artifact, the bytes ORO receives, not to the
   `miners/` file. Your section 26 already says this for paid evaluations.
   For similarity it is your release-gate decision 6.

## 4. ORO's similarity check: what is known

From Kevin's analysis of December 9:
- the public validator code, `public/oro` at `6b1342b`;
- ORO SDK 7.0.2;
- the official [code requirements](https://oroagents.com/docs/miners/code-requirements),
  re-read December 9.

**Where the check runs.**
- **Not in the validator.** The public validator code has no similarity or
  plagiarism code. Validators download the admitted bytes and run them
  (`subnet/validator/sandbox_runner.py`, `download_agent`).
- **On the ORO backend, at submission.** The check runs before a version is
  admitted. ORO publishes no code for it.
  - If the similarity service is down, the submission fails with
    `503 SIMILARITY_CHECK_UNAVAILABLE`. It is never admitted unchecked.
- **Reported as a 422.** A rejection comes back as
  `422 CODE_ANALYSIS_ERROR`, which has a `violations` list (rule, severity,
  message, line).
  - The CLI prints that list when the server sends one (`oro_sdk/cli.py`).
  - Our two rejections with recorded output printed no violation lines: the
    empty upload of December 7 and `kai` on ridge `hot1`. So the server
    withholds the rule for anti-cheating rejections.
  - The same message also rejected an empty file. The message alone therefore
    does not tell plagiarism apart from other integrity rules.

**What the documentation says.**
- The comparison is structural, beyond plain text. Renaming, reordering and
  cosmetic changes do not bypass it.
- Code that cannot be reached from `agent_main` is ignored.
- Code and prompts are checked separately.
- Every hotkey is a separate miner, even on one coldkey.
- A hotkey's own earlier versions are never compared. A discarded agent
  counts for nothing.
- Public code, including the public reference agent, is not counted. Code
  shared among many miners but unpublished is still unpublished.
- These are flagged:
  - copies that change only names, models or configuration;
  - copies with added functions that never run;
  - the same agent from several hotkeys.
- No threshold or algorithm is published.
- Static analysis must finish within 30 seconds.
- A version found on later review to break the rules can be discarded.

## 5. Open items, not decided here

- **Release-gate decisions 1-6** in
  [release-gate/README.md](release-gate/README.md#decisions-needed): the
  collision register, neutral values, the X0 prompt headings, list scope,
  submission path, and the precheck on release artifacts. These await the
  user's decision.
- **D13-D16 in AGENTS.md.** Your proposal
  [guideline-proposals-2026-12-09-d13.md](guideline-proposals-2026-12-09-d13.md)
  (D13-D15) and D16 (size: release artifact under 1,000,000 bytes, source
  under 900,000) are recorded in your remediation note, not yet in AGENTS.md.
  Kevin's session records them when the user confirms the wording. Until then,
  the "Standing build instructions narrowed for X0" section still reads "zero
  wrong orders and declines".
