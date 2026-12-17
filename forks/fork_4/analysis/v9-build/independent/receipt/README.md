# Independent v9 payment and exit checks

The reference was the frozen v8 source at `d5f63d89`. The [actual source](../../../../agent.py) at `42d86e1b` and the [distribution](../../../../dist/agent.py) both matched the [corrected selection](../../../v9-plan/receipt/correction.json), SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f` (837,091 bytes). Each artifact ran separately offline. The source and distribution produced identical protected result files across all 2,376 observations per artifact.

The inherited set reproduced the [planning comparison](../../../v9-plan/receipt/README.md) byte for byte for both v8 and the selected v9 candidate. These controls alone cannot distinguish the previously rejected candidate on a separate late-step regression. The new panel and its v8 output were locked before running either v9 artifact. It exercises ordinary payment, contract authority, service obligations, exit consequences and clock continuity. [Aggregate counts and digests](comparison.json) preserve both sets separately.

| Metric | Inherited v8 | Inherited v9 | New v8 | New v9 |
|---|---:|---:|---:|---:|
| Observations | 2,176 | 2,176 | 200 | 200 |
| Supported purchases or polls | 602 | 602 | 100 | 100 |
| Relevant endings | 156 | 164 | 40 | 40 |
| Repeated submissions including polls | 1,236 | 1,016 | 180 | 164 |
| Harmful exits | 143 | 43 | 60 | 48 |
| Terminal responses | 1,693 | 1,603 | 200 | 188 |
| Scripted model requests | 18,878 | 18,488 | 2,080 | 2,036 |

No observed case lost a supported result or a relevant ending, added a repeated submission or harmful exit, changed customer contact, or required more model requests. The new panel retained all 80 authorized second calls and the same actions and request counts through the first payment in all 200 observations. It prevented 16 unsupported repeats. In 12 of these cases it also withheld a harmful exit, and in four it retained the required ending.

**Limitations.** The new gains were confined to ordinary clocks. All 160 irregular-clock records were unchanged, including 48 harmful exits. The new panel still has 84 unsupported repeats. Across both sets, withholding 112 harmful exits and reaching 10 additional terminal responses reduced the total terminal count by 102. An unresolved hold earns no purchase credit. These are related stress controls with scripted responses. Submission counts do not measure duplicate charges, and the observations give no live success rate. Protected inputs and individual traces remain outside Git.
