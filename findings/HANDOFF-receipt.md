# HANDOFF-receipt: frame receipt encoding, PowHSM probes, two peg-out frames, atomic batches

This is a self-contained summary for another Claude session. Full detail is in `RECEIPT-FINDINGS.md` (same directory), the brief is
`TASK-receipt-batch.md`, and data and scripts are in `timings/receipt/`. It reports numbers only, with no interpretation. Spec: EIP-8141 @ `dc5d5fa`.

## Status
Parts 1–4 are done and all have results. Nothing was pushed anywhere.

## Code and commits (local)
- **rskj:** worktree `rskj-receipt`, branch `receipt-spike` (from `hsm-spike`), all GPG-signed:
  - `54fc50151`: part 4 tests, written before the implementation;
  - `f2b54e1cc`: part 4 implementation;
  - `55accaca6`: part 1 encoding, RPC fix, round-trip checks and the part 3 test.
- **rsk-powhsm:** branch `hsm-spike`, both **unsigned** (GPG failed; you allowed unsigned):
  - `d6032dd`: probe for run 2;
  - `6e3110f`: probe for run 3.
- **Build:** podman `eclipse-temurin:17-jdk` arm64, `./gradlew --offline`. TCPSigner runs in `hsm:mware` amd64.

## Results
- **Part 1 (run):** encoding `0x06 || rlp([empty, cumGas, bloom, logs, payer, [[status, gas, log_count]…]])`, used at all three receipt sites. `rebuildFrameView()` rebuilds the EIP's per-frame view, and the derived status is success when no frame has status 0.
  - **Round trip:** 92 of 92 checks matched, covering every frame shape in the spike, fee, pool and HSM tests plus the added shapes (no logs, reverted frame with logs, 64 frames, batches).
  - **Not carried:** only the EIP's `[execution, state]` gas pair.
  - **Size:** 298 bytes against 39 for the EIP shape (no logs); 2,161 against 2,078 (64 frames).
  - **Mixed block:** log indexes are continuous; the bloom and receipts root are computed with no special case.
  - **RPC:** only `gasUsed` needed a change (it was `0x0`); `Web3Impl` now derives it from the cumulative gas for frame receipts too.
  - **Broke and fixed:** in-memory `gasUsed` was cleared at first, which failed `FramePoolPolicyTest.p2`.
- **Part 2 (run, TCPSigner v6.0.0):**
  - run 1 (`df55641`): refused, `0x6A8B` "Invalid transaction type 6", `auth_receipt.c:276-278`;
  - run 2 (accept `0x06`): refused, `0x6A8B` "Receipt had 6 elements", `auth_receipt.c:154-158`;
  - run 3 (+ six fields for type 6): **accepted at the receipt stage**; the device hash equals keccak of the receipt bytes; it later fails `0x6A92` on the dummy proof, as the control does;
  - legacy control: accepted in all runs.
  - Diffs are in `timings/receipt/part2/probe*.diff`.
- **Part 3 (run):**
  - **Two `releaseBtc` frames:** statuses `[1,1,1]` and two queue entries (50,000,000 and 70,000,000 sat, same destination), both carrying the frame tx hash.
  - **`updateCollections`:** one batch peg-out with two separate outputs to the same address (49,985,650 and 69,985,650) plus change. Outputs plus fee (28,700) equal 120,000,000. `batch_pegout_created` lists the frame tx hash twice.
  - **Atomic variant (second frame reverts):** the queue entry and value were rolled back, and the user paid only the fee.
- **Part 4 (run):**
  - **Before the implementation:** 7 of 14 tests failed (every dynamic batch rule, plus TSTORE leaking `0x42` into the next frame). The static-rule tests passed only because the spike rejected every flagged frame.
  - **After:** 14 of 14 pass.
  - **Changed:** the frame loop in `TransactionExecutor`, `FrameTransaction` static rules and `FrameContext.skipFrame`. The repository journal was not changed.
  - **EIP open choices:** eight are listed in the findings (skipped SENDER check, TSTORE inside a batch, status 1 of unrolled frames, state gas n/a, …).
- **Existing tests (run, final):** 725 tests, 1 failure, which predates this task (`TypedTransactionReceiptTest.receiptEncodeDecode`, a test-helper throw for TYPE_6 from spike commit `7b1f4e143`; it fails identically on `hsm-spike`).
