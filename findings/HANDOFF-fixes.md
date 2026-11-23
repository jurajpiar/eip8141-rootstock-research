# HANDOFF-fixes: prototype bugs fixed, conformance measured again

Full detail: `FIXES-FINDINGS.md`. Logs and reports: `timings/fixes/`. Numbers only.

## Status
- **Done:** all seven items have a commit, and part 3 has its three results.
- **Branch:** `fixes-spike` (worktree `rskj-fixes`, from `conformance-spike` `bd99ca62f`).
- **Untouched:** no main code under `co/rsk/peg`, and the conformance harness's comparison rules.
- **Nothing published:** no push.

## Commits (one per item)

| Item | Commit | New tests |
|---|---|---|
| B1: FRAMEDATALOAD, FRAMEDATACOPY, SIGPARAM, SIGDATACOPY | `ab86b1558` | 19 |
| B2: approval context journaled with call and creation reverts | `0b472b776` | 5 |
| B3: default code decided from the target's own code | `12a35ef2d` | 5 |
| B4: expiry verifier frame rules | `e529bc9b4` | 8 |
| B5: nonce, fee, frame value and total frame gas bounds | `ccba95279` | 5 |
| 6: state-gas introspection stand-ins (0x09, 0x0b, TXPARAM 0x0c) | `fbd1d1fe5` | 3 |
| 7: self-destruct list. Tests only: the behaviour already held, and the `deletedAccounts` set is block-level and never written during a transaction | `fc6ab70c2` | 5 |

For B2 and B3, the non-control tests fail when the fix is disabled.

## Measurements
1. **Conformance, same fixtures (`f6c11c6db`):**
   - A+B: 366 ran, **335 passed** (was 312), 12 rejected by a known rule, **19 differ** (was 42).
   - **All 21 bug cases pass. No regressions.**
   - **Known deviations:** 13 of the 15 are unchanged. The 2 introspection cases now pass, because `FRAMEPARAM` 0x09
     returns the declared state limit the fixture stores.
   - **Unregistered:** the 6 U1 contract-nonce cases are unchanged.
   - **Class C:** 2 refill cases now pass, and 7 others no longer halt but still differ in values.
   - **Previously vacuous passes:** the 7 still pass, now on the opcodes' own halt conditions, each covered by a unit
     test. The exception type is the same as for an invalid opcode, so the harness alone cannot tell them apart.
2. **Earlier frame tests, plus the VM packages:** 1,792 tests, **1 failed**, 33 skipped. The failure is the known
   `TypedTransactionReceiptTest.receiptEncodeDecode`, already failing on `receipt-spike` and `hsm-spike`. All 134
   `co.rsk.frametx` tests pass (2 skipped, both gated by environment).
3. **Pull request head:** still `4391c9570`. It fills 459 fixtures.
   - **3 cases added:** the explicit-digest default-code refusals. They pass.
   - **0 removed.**
   - **4 cases with a changed expectation:** the refused-APPROVE memory-expansion test was restructured, with a
     separate payer and 3 frames. They pass.
   - **Everything else is unchanged.**
   - **Reference implementation:** three files under `src/`, with no rule change. APPROVE is untouched; the
     state-gas refund is refactored into `refund_state_gas`; and the token count uses a literal 4 instead of a
     constant that also equals 4.

## Notes
- **Flaky build step:** the adjusted harness pass failed at build level on its first attempt twice. Each time, the
  retry succeeded unchanged. The cause was not established.
- **Rerunning:**
  - Harness: `timings/conformance/harness/run.sh`, with the `-w` path pointed at `rskj-fixes`.
  - Single test classes: `timings/fixes/runtest.sh <pattern>`.
  - The container `conf-jdk` must be running (`podman start conf-jdk`).
