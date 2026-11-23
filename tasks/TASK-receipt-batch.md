# Task: receipt encoding, two peg-out frames, atomic batches and transient storage

Paste this into Claude Code, or tell it: "read TASK-receipt-batch.md and do it". It builds on the earlier work (`HSM-FINDINGS.md`, the `hsm-spike` branches, the TCPSigner build under podman).

## Why
Four things about frame transactions on Rootstock have positions on paper and no test. Predictions are already logged, so report what you find and do not interpret it. Where the EIP text is ambiguous or cannot be implemented on Rootstock as written, say so explicitly: that is a result, not a failure.

Spec: EIP-8141 at ethereum/EIPs `dc5d5fa` (the same commit as before).

## Guardrails
- Local only. No git push from any repository. Commits may be unsigned if signing fails; say so.
- rskj work goes in a new worktree `rskj-receipt` on a new branch `receipt-spike` created from `hsm-spike`. Do not modify the other worktrees or branches.
- Prototype code (the frame transaction spike: `org.ethereum.core.frame`, the frame paths in `TransactionExecutor`, receipt construction, VM opcodes) may be changed. Nothing under `co/rsk/peg` in main code may be changed. If a part seems to need that, stop and report.
- rsk-powhsm: any firmware edit is a probe on the local `hsm-spike` branch only, labelled as a probe in the commit message, and listed line by line in the findings.
- Use podman for anything that needs x86. Nothing here touches a Boton box or a live node.
- Do not print secrets or environment variables.

## Part 1: the Rootstock receipt encoding
Implement this encoding for frame transaction receipts, replacing whatever the spike builds today, at every site that constructs a receipt (the spike found three):

```
0x06 || rlp([empty, cumulative_gas, bloom, logs, payer, frame_results])

logs          = the flat list of all logs the transaction emitted, in frame order
bloom         = the bloom of that flat list
frame_results = [[status, gas_used, log_count], ...]   one entry per frame, in order
status        = 0 failed, 1 succeeded, 2 skipped (atomic batch)
gas_used      = gas the frame used (one number: Rootstock has one gas pool per frame)
log_count     = how many entries of `logs` belong to this frame
empty         = an empty byte string (no transaction-level status in consensus)
```

Then write a function that rebuilds the EIP's view from the stored receipt: the payer, and for each frame its status, gas used and its own logs (the next `log_count` entries). Add a derived transaction status for RPC: success when no frame has status 0.

Record:
1. Round trip (encode, store, decode, rebuild view) for every frame transaction shape the existing spike and pool tests produce, plus: a frame with no logs, a reverted frame that had emitted logs, a transaction with 64 frames, and the atomic-batch cases from part 4.
2. For each: is the rebuilt per-frame view equal to what an EIP-shaped receipt would have held? Note any information the encoding cannot carry.
3. Log indexes across a block containing legacy and frame transactions: continuous and in order?
4. The block's logs bloom and receipts root: computed without special cases?
5. `eth_getTransactionReceipt` and `eth_getLogs` paths (`TransactionReceiptDTO`, `LogFilter`): what had to change, if anything, for a frame receipt to be served. Gas used is not in the top-level fields, as for the typed receipts of RSKIP-546.
6. Anything in rskj that reads a receipt and broke.

## Part 2: that receipt on the PowHSM emulator
Using the refund case from `HSM-FINDINGS.md` part A (a frame transaction calling `registerBtcTransaction` on a refundable peg-in), take the new receipt bytes and run the sign request to the receipt stage on the TCPSigner, three times:

1. Firmware at `df55641`, unmodified. (Expected: refused for the type byte.)
2. Probe: the type check accepts `0x06`, nothing else changed.
3. Probe: the type check accepts `0x06` and a type `0x06` receipt is allowed six top-level fields.

For each: accepted or refused at the receipt stage, the error code and line. For the probes, list the exact firmware diff. If run 3 is still refused, find the smallest further change that gets the receipt past the receipt stage and list it, or stop and say what blocks it. Also run the legacy control to show the harness still works.

## Part 3: two peg-out frames in one transaction
On unmodified Bridge code, in regtest:

1. One frame transaction with two SENDER frames, each calling `releaseBtc` with a different value above the minimum. Record: both frames' status, the release request queue entries (destination, amount, stored hash), the `release_request_received` events, and whether the two entries carry the same hash.
2. Then advance until the federation's `updateCollections` processes the queue (reuse an existing peg-out batching test's way of doing this). Record the batch peg-out transaction, its outputs and amounts, the batch event and the hashes it lists. Do the amounts add up to the two requests?
3. Variant: the two frames in an atomic batch where the second fails (for example a value below the minimum is not a failure, so pick a real revert). Is the first request rolled back from the queue, and is the value returned to the sender? This depends on part 4.
4. Anything that throws, loses a request, merges two requests or misreports an amount.

## Part 4: atomic batches and transient storage
The spike parses the atomic batch flag and does not clear transient storage between frames. First write the tests against the spike as it stands and record which fail. Then implement what is missing and record what had to change and where.

Atomic batch rules to test (EIP "Behavior", step 3, and "Constraints"):
- A batch is a maximal run of frames where each but the last has the flag. All succeed, or state returns to what it was before the batch began.
- When a frame in the batch fails, the remaining frames of the batch are skipped, with status 2.
- Logs of batch frames that had already run are discarded. Their receipts keep their execution status and gas used, with no logs.
- Gas allotted to skipped frames is refunded at settlement.
- Static rules: the flag is invalid on a VERIFY frame, on the last frame, when the next frame is VERIFY, and a batch frame may not have an approval scope.
- A frame after the batch runs normally.
- The approval context (`payer`, `sender_approved`) is unaffected by a batch rollback.

Transient storage: `TSTORE` in one frame, `TLOAD` in the next returns zero. Within one frame, across nested calls, it persists as usual.

Record, for each rule: the test, pass or fail before the implementation, pass or fail after. Record which classes changed and whether any change fell outside the frame executor and its journal. Record every place where the EIP's text left a choice open or could not be followed on Rootstock.

## Output
1. `RECEIPT-FINDINGS.md` in the root of `EIP-8141-on-rsk/`: one section per part, each statement marked run or read, with what did not work.
2. `HANDOFF-receipt.md`: a short summary.
3. Receipt hex dumps, logs and scripts under `timings/receipt/`.
4. Commits on `receipt-spike` (rskj) and, for the probes, on `hsm-spike` (rsk-powhsm). List the hashes.

## Done when
Every part has a result or an explicit "could not run, because". The existing spike, fee, pool and HSM tests still pass on `receipt-spike`, or the ones that no longer pass are listed with the reason. Then stop.
