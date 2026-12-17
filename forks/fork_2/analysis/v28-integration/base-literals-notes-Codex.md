# Common literal changes in v28

The standalone pass saved 98 bytes in each of the two sources identified by SHA-256 in [the comparison](base-literals-Codex.json). These are the same savings on two inputs. Count them once in a combined build.

- Removing a redundant zero from 53 float exponents saved 53 bytes. Writing the floating-point default `1000000000.0` as `1e9` saved nine more.
- Joining two pairs of adjacent plain string tokens saved 36 bytes. The payment evidence prompt and the raw pause pattern each retain their exact runtime text. Neither joined line exceeds 165 characters.
- The pass skips `_Limits`, `request_scope`, `read_budget`, `record_spending`, `note_reply` and `purchase_hold`. It leaves f-string contents unchanged.

With `A` set to the directory containing the pinned reference copies, run from `private/oro` with assertions enabled.

```sh
python3 -IB forks/fork_2/analysis/v28-integration/base-literals-Codex.py "$A/base.py" "$A/odank.py"
```

Both inputs passed idempotence, AST equality excluding source positions, and recursive comparisons of instructions, exception tables, names, function signatures and typed constants. Python compares an integer and an equal float inside a tuple as equal. Testing that case exposed a gap in the first checker. The checker now records types inside tuples and frozen sets and compares floats by hexadecimal value. It detected both an altered tolerance and an integer substituted for the float default. Source line positions can change after the joins.

A separate order check rebuilt the expanded reference from the base using the prior reserve, initial, reply, original, dialogue, amount, now and coexist steps. Applying the literal changes before or after those steps yielded identical source bytes. Applying them before or after `compact-authority-Codex.py` on the expanded reference also yielded identical bytes. These checks cover source composition and literal preservation. Checkout behavior requires separate tests.
