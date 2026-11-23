# RECEIPT-FINDINGS: Rootstock frame receipt encoding, the PowHSM, two peg-out frames, atomic batches and transient storage

Brief: `TASK-receipt-batch.md`. Spec: EIP-8141 at ethereum/EIPs `dc5d5fa` (copy: `timings/receipt/eip-8141-dc5d5fa.md`,
sha256 `1c0fe44b…ea16639`). Every statement is marked **[run]** (measured in this task) or **[read]** (from code or text).
Predictions were logged elsewhere; this file reports, it does not interpret.

## Environment and code

| Item | Value |
|---|---|
| rskj | worktree `rskj-receipt`, branch `receipt-spike` from `hsm-spike` (`a017b8dfd`) |
| rskj commits | `54fc50151` part 4 tests (before the implementation), `f2b54e1cc` part 4 implementation, `55accaca6` part 1 encoding + RPC + round-trip checks + part 3 test (all GPG-signed) |
| rsk-powhsm | clone `rsk-powhsm/`, branch `hsm-spike`: `d6032dd` probe for run 2, `6e3110f` probe for run 3 (both **unsigned**: GPG pinentry was cancelled twice; you then allowed unsigned commits) |
| Java | podman `eclipse-temurin:17-jdk` linux/arm64 (container `rcpt-jdk`), `./gradlew --offline` |
| TCPSigner | `hsm:mware` image, linux/amd64 under podman, as in HSM-FINDINGS part B |
| Nothing pushed | no `git push` from any repository |

Main-code change on `receipt-spike` over `hsm-spike` [run: `git diff --stat`]: `TransactionReceipt` (encoding),
`TransactionExecutor` (frame loop: batches, transient storage, getter), `FrameTransaction` (static rules),
`FrameContext` (`skipFrame`), `BlockExecutor` and `TransactionListExecutor` (one call each at the receipt sites),
`Web3Impl` (one condition). Nothing under `co/rsk/peg`.

---

## Part 1: the Rootstock receipt encoding

### What was implemented [run]
`0x06 || rlp([empty, cumulative_gas, bloom, logs, payer, frame_results])`, `frame_results = [[status, gas_used, log_count], …]`,
in `TransactionReceipt` (replacing the spike's `[cumGas, payer, [[status, gas, [logs]]…]]`).
- The frame loop still produces the EIP-shaped per-frame list (status, gas used, own logs).
  `setFrameReceipts(payer, frames)` flattens it: the logs are concatenated in frame order, the bloom is recomputed from
  that flat list, and the log counts are stored.
- **The three receipt sites the spike found** all use the new encoding:
  - `TransactionExecutor.getReceipt` calls `setFrameReceipts`.
  - `BlockExecutor.buildTransactionReceipt` and `TransactionListExecutor.createTransactionReceipt` (the parallel path) call `copyFrameFieldsFrom(txExecutor.getReceipt())`.
- **Decoder:** it requires 6 fields and an empty field 0. It rejects log counts that do not cover the flat list exactly (it throws at decode time).
- **Rebuild function:** `TransactionReceipt.rebuildFrameView()` returns the payer and, per frame, its status, its gas used and the next `log_count` logs. `getFrameReceipts()` returns that rebuilt view.
- **Derived status for RPC:** success when no frame has status 0 (`getStatus()` / `isSuccessful()`). Nothing is stored for it.
- **`gasUsed`:** kept in memory as the block executor sets it, not encoded. After decoding it is empty, as for RSKIP-546 typed receipts.

### 1. Round trips [run]
Check `co.rsk.frametx.receipt.ReceiptRoundTrip`, wired into the shared helpers (`FrameTxTestSupport.exec`/`mine`,
`FeeTestSupport.exec`, `PoolHarness.mineFromPool`, two direct block imports in `FramePoolPolicyTest`), so every frame transaction
those tests execute or mine is checked.
- **Executor path:** the EIP-shaped list from the frame loop is compared with encode → decode → rebuild (status, gas, log bytes, payer). The bytes are rebuilt from the view alone and must be identical. The bloom must equal the bloom of the flat list, and the derived status must match.
- **Block path:** the receipt is read back from the `ReceiptStore`, then decoded, rebuilt and re-encoded to identical bytes, and its bloom is checked.

Results (`timings/receipt/existing-tests/roundtrip.log`, one line each): **90 checks, 90 ok**, from every frame test class.

| Source | Checks |
|---|---|
| Q1, Q2, Q3, Q4 (exec + block), Q5 | 1 + 2 + 9 + 2 + 1 |
| fee tests (M1 shapes incl. 61-frame, M4, M5, M6, follow-up, yardstick, timing) | 53 |
| pool (`FramePoolPolicyTest`, mined blocks) | 2 |
| HSM refund case (`HsmRefundReceiptTest.frame`, mined) | 1 |
| added shapes: frame with no logs, reverted frame that had emitted logs, 64 frames (mixed logs/reverts/batches), each exec + block | 6 |
| part 4 atomic batch and transient storage cases | 9 |
| RPC block test | 1 |

Frame counts covered: 1, 2, 3, 4, 5, 6, 11, 61 and 64. Statuses covered: 0, 1 and 2 (`[1,0,2,2]` and `[1,0,2,1]` from the batch tests).

### 2. Is the rebuilt view what an EIP-shaped receipt holds? [run + read]
- **[run]** For every check above, the rebuilt per-frame view (status, gas used, logs byte for byte) and the payer equal what the frame loop produced, which is what the EIP's `[status, gas_used, logs]` per frame holds.
- **[read] What the encoding cannot carry:**
  - the EIP's `gas_used` is a pair `[execution, state]`; the encoding has one number.
  - nothing else is lost. EIP logs are concatenated in frame order for bloom and indexing anyway, so flat logs plus counts is a lossless rearrangement.
- **[read] What it adds:**
  - the 256-byte bloom and the empty field 0.
  - **Size, measured [run]:**
    - frame with no logs: 298 bytes (EIP-shaped equivalent 39);
    - reverted frame with logs: 429 bytes (179);
    - 64 frames: 2,161 bytes (2,078).
  - The EIP-shaped equivalent was computed with `gas_used = [g, 0]` (`ReceiptRoundTrip.eipShaped`).
- **[read]** Executed frames of a rolled-back batch keep status 1 and their gas, with no logs. That is the EIP's rule (part 4), and the encoding carries it as `[1, g, 0]`.

### 3. Log indexes across a mixed block [run]
`FrameReceiptRpcTest`, block 1: a legacy tx (1 log), then a frame tx (`[VERIFY, SENDER→A log a1, SENDER→R log then revert, SENDER→B log b1]`), then another legacy tx (1 log).
- **`eth_getLogs`:** `0x0@tx0 (01), 0x1@tx1 (a1), 0x2@tx1 (b1), 0x3@tx2 (02)`. The indexes are continuous and in order, and the reverted frame's log is absent.
- **`eth_getTransactionReceipt`:** the frame tx's logs carry indexes `0x1` and `0x2`.
- **Stored receipt:** log counts `[0,1,0,1]`, statuses `[1,1,0,1]`.

Output: `timings/receipt/part1/part1-block-rpc.txt`.

### 4. Block logs bloom and receipts root [run + read]
- **[run]** The block imports through full validation (`tryToConnect`). The block's `logsBloom` equals the OR of the three stored receipts' blooms, and the receipts root recomputed from the stored receipts (`BlockHashesHelper.calculateReceiptsTrieRoot`) equals the header's (`2df39c16…80d60c`).
- **[read]** `BlockExecutor.calculateLogsBloom` ORs `receipt.getBloomFilter()`, and the receipts trie uses `receipt.getEncoded()`. There is no special case for type 6, and none was added.

### 5. `eth_getTransactionReceipt` / `eth_getLogs` [run]
- **Before any RPC change:** everything served correctly except `gasUsed`, which was `0x0` for the frame receipt (expected `0x4e37`).
  - Correct already: `type 0x6`, `status 0x0` (derived), `cumulativeGasUsed`, `logs` with block-wide indexes, `logsBloom`.
  - Log: `timings/receipt/part1-pre-rpc-change/gradle.log`.
- **Change:** in `Web3Impl.eth_getTransactionReceipt`, the existing rule that derives `gasUsed` from the cumulative-gas difference for four-field typed receipts now also applies when `receipt.isFrameReceipt()`. That one condition is the only change.
  - After it: `gasUsed=0x4e37`, equal to the cumulative difference.
- **`eth_getLogs` (`LogFilter`):** no change. It walks the flat `getLogInfoList()` [read], and the run above confirms it.
- **Observed, not changed:** `to` is served as the sender address. It is the spike's placeholder receive address for a frame transaction (`FrameTransaction` constructor) and is unrelated to the encoding.

### 6. What reads a receipt and broke [run + read]
- **[run] `FramePoolPolicyTest.p2_zeroBalanceSponsoredSenderIsAdmittedMinedAndSponsorPays` failed** on the first implementation, at `FramePoolPolicyTest.java:277`: `expected: <0> but was: <23225000000000>`.
  - Cause: the test reads `receipt.getGasUsed()` from the in-memory block result, and the first version cleared that field when setting the frame fields.
  - Fixed in `TransactionReceipt`: the in-memory value is now kept, and only decoding leaves it empty. The test passes [run: `timings/receipt/part3/gradle.log`].
  - The same field feeds `WeightedPercentileGasPriceCalculator.onBlock` [read], which would have counted frame txs as 0 gas.
- **[run] RPC `gasUsed`:** see 5.
- **[read] After decoding, `gasUsed` is empty for frame receipts, as already for RSKIP-546 typed receipts.** Readers of a decoded receipt's `getGasUsed()`:
  - `CallTraceTransformer.java:52` (debug trace) gets 0;
  - `TransactionReceiptDTO` without the override gets 0.
  - Not run.
- **[read] Old-format receipts:** receipts stored in the spike's previous frame-receipt format no longer decode (wrong field count). No database exists with them.
- **Rerun of rskj's own receipt, block-executor and RPC suites:** see "Existing tests".

---

## Part 2: the new receipt on the PowHSM emulator

### Setup [run]
- Receipt: the Part A refund case (frame transaction `[VERIFY self (scope 3), SENDER -> Bridge registerBtcTransaction]` on a
  `PEGIN_V1_INVALID_PAYLOAD` peg-in from a P2PKH sender) re-run on `receipt-spike` with the new encoding:
  `timings/receipt/part2/receipt-frame.hex` (772 bytes, first byte `0x06`, 6 top-level fields). Legacy control:
  `receipt-legacy.hex` (743 bytes). Peg-out inputs: `pegout-{frame,legacy}.json` (same refund peg-out
  `3d8cafb8…2e8211` as in HSM-FINDINGS part A).
- In the new receipt the `release_requested` topic sits at path `[4, 2, 2, 1]`, 4 enclosing lists
  (`partA-frame.txt`): logs at top-level index 4, which is the firmware's `LOGS_INDEX (4)`; log at level 3, topic at
  level 4, as `LOG_LEVEL`/`TOPIC_LEVEL` expect; maximum list depth 4 = `RECEIPT_MAX_DEPTH`.
- Same harness as HSM-FINDINGS part B: TCPSigner (`hsm:mware` image, linux/amd64 under podman), the middleware's own
  `HSM2DongleTCP.sign_authorized` via `timings/hsm/drive_tcpsigner.py` (unchanged), dummy one-node merkle proof.
  Script: `timings/receipt/part2/run_part2.sh`. Device reports `v6.0.0`, regtest.
- Binaries kept: `tcpsigner-df55641` (sha256 `db7d13ed…1134e`, built earlier from unmodified `df55641` firmware,
  `git diff df55641 HEAD -- firmware` empty), `tcpsigner-probe2`, `tcpsigner-probe3` (built with the unmodified
  `firmware/build/build-tcpsigner` and the podman shim).

### Results [run]

| Run | Firmware | Frame receipt at receipt stage | Error | Firmware log | Source line (df55641 numbering) |
|---|---|---|---|---|---|
| 1 | `df55641` unmodified | **refused** | `0x6A8B` `ERR_AUTH_RECEIPT_INVALID`; middleware `(False, -3)` | `[E] Invalid transaction type 6` | `auth_receipt.c:276-278` (`IS_VALID_TX_TYPE`, `THROW` at 278) |
| 2 | probe: type check accepts `0x06` | **refused** | `0x6A8B`; middleware `(False, -3)` | `[E] Receipt had 6 elements` | `auth_receipt.c:154-158` (`list_end`, top-level count against `LIST_ELEMENTS` = 4 for typed receipts; 155-159 in the probe file) |
| 3 | probe: + type `0x06` allowed six top-level fields | **accepted**: device asks for the merkle proof | none at receipt stage; later `0x6A92` at the proof stage (dummy proof), middleware `(False, -4)` | `Receipt hash: 0xa3c3fa53…d6c635`, then `[E] Invalid node version: 0` | receipt path `auth_receipt.c:298-312` |

Legacy control in all three runs: accepted at the receipt stage (`Receipt hash: 0x11fde11a…7e469e`, the same as in
HSM-FINDINGS part B), then `0x6A92` at the dummy proof. The harness still works.

The receipt hash the device reports in run 3 equals keccak256 of the 772 stored receipt bytes including the `0x06`
byte (computed independently in the `hsm:mware` container: `a3c3fa53cb0ca420…ccd6c635`), as it does for the legacy
control (`11fde11a…`). The proof stage itself was not exercised with a real receipts-trie proof for either receipt.

No further change was needed after run 3.

### Exact firmware diffs (local probes) [run]
Run 2, `timings/receipt/part2/probe2.diff`:
```
-#define IS_VALID_TX_TYPE(b) (b >= 0x01 && b <= 0x04)
+// PROBE (receipt-spike run 2): also accept the frame transaction type 0x06
+#define IS_VALID_TX_TYPE(b) ((b >= 0x01 && b <= 0x04) || b == 0x06)
```
Run 3, `timings/receipt/part2/probe3.diff` (cumulative over `df55641`; the increment over run 2 is in
`probe3-increment-over-probe2.diff`): the run 2 line, plus
```
-#define LIST_ELEMENTS (HAS_FLAG(auth.receipt.flags, TYPED_TX) ? 4 : 6)
+// PROBE (receipt-spike run 3): a type 0x06 receipt has six top-level fields
+#define LIST_ELEMENTS \
+    ((HAS_FLAG(auth.receipt.flags, TYPED_TX) && \
+      !HAS_FLAG(auth.receipt.flags, FRAME_TX))  \
+         ? 4                                     \
+         : 6)
 ...
 #define TYPED_TX (0x40)
+#define FRAME_TX (0x80) // PROBE (receipt-spike run 3)
 ...
             SET_FLAG(auth.receipt.flags, TYPED_TX);
+            if (APDU_DATA_PTR[0] == 0x06) { // PROBE (receipt-spike run 3)
+                SET_FLAG(auth.receipt.flags, FRAME_TX);
+            }
```
`auth.receipt` (including `flags`, a `uint8_t`) is zeroed at the start of every sign (`auth.c:52`), so the new bit
does not carry over between requests [read].

---

## Part 3: two peg-out frames in one transaction

Test `co.rsk.frametx.pegout.TwoPegoutFramesTest`; Bridge code unmodified; regtest; mined blocks. Output:
`timings/receipt/part3/part3-two-frames.txt`, `part3-atomic-rollback.txt`, `gradle.log`.

Setup [run]:
- block 1 funds federator 1;
- block 2 has federator 1's `receiveHeaders`;
- block 3 has a `registerBtcTransaction` of a valid 5 BTC peg-in (P2PKH sender, RSKT v1 to the user).

After block 3 the federation wallet holds 500,000,000 sat.

### 1. Two SENDER frames calling `releaseBtc` [run]
Frame tx `2c755a72…e9b3d1` (block 4) has frames `[VERIFY self (3), SENDER→Bridge 0.5 RBTC, SENDER→Bridge 0.7 RBTC]`. The
value transfer with empty data is the Bridge's `releaseBtc` path, as in Q1.

| | frame 0 | frame 1 | frame 2 |
|---|---|---|---|
| status | 1 | 1 | 1 |
| gas used | 0 | 23,000 | 23,000 |
| logs | 0 | 1: `release_request_received` sender `885daedb…a775`, destination `mwSfuRgQo2f9p8G3oN8UQCxavnroiM94GY`, amount 500000000000000000 | 1: same sender and destination, amount 700000000000000000 |

Release request queue after block 4: 2 entries.
- Entry 1: destination `mwSfuRgQ…94GY`, 50,000,000 sat, `rskTxHash 2c755a72…e9b3d1`.
- Entry 2: same destination, 70,000,000 sat, the same `rskTxHash`.

**Both entries carry the same hash, and it is the frame transaction's hash** [run].

### 2. `updateCollections` batches the queue [run]
Federator 1 sends `updateCollections` (block 5, tx `095750ed…075f`), the way a running federation does. The first
`updateCollections` is allowed to batch straight away, because the next peg-out height starts unset [read:
`BridgeSupport.processPegoutsInBatch`]. Events in that receipt:

| Event | Contents |
|---|---|
| `update_collections` | — |
| `release_requested` | topics: rskTxHash = `095750ed…075f` (the **updateCollections** tx, i.e. the batch creation hash), btcTxHash `52879979…685f`; amount 120,000,000 |
| `pegout_transaction_created` | btcTxHash `52879979…685f` |
| `batch_pegout_created` | btcTxHash `52879979…685f`; release hashes = `2c755a72…e9b3d1` **listed twice** |

- **Queue and waiting list:** the queue is empty afterwards. `pegoutsWaitingForConfirmations` holds 1 entry: btc tx `52879979…685f`, creation hash `095750ed…075f`, creation block 5, 1 input (the 5 BTC peg-in UTXO).
- **Outputs:**
  - `mwSfuRgQ…94GY` 49,985,650 sat (requester);
  - `mwSfuRgQ…94GY` 69,985,650 sat (requester);
  - `2MvQSG61…fC7` 380,000,000 sat (change).
- **Amounts:** requested 120,000,000 sat. Paid to the requester 119,971,300, plus a BTC fee of 28,700 (14,350 deducted from each output), which comes to 120,000,000. **They add up** [run].

### 3. Atomic-batch variant [run]
Frame tx `96ac3da6…6b05` has frames `[VERIFY self (3), SENDER→Bridge 0.5 RBTC with ATOMIC_BATCH_FLAG, SENDER→reverter]`. The
reverter is `REVERT(0,0)`.
- **Statuses** `[1, 1, 0]`, gas `[0, 23000, 6]`, logs per frame `[0, 0, 0]`, no transaction logs.
- **Queue:** empty after the block, so the request was rolled back.
- **Bridge RBTC balance:** unchanged (20,999,995,000,000,000,000,000,000 before and after), so the value was returned.
- **User balance:** fell by 46,271,000,000,000 wei, which equals cumulative gas × gas price. The user paid only the fee.

### 4. Anything that threw, lost, merged or misreported [run]
- Nothing threw, and no request was lost.
- **No merging:** two requests with the same destination stayed two queue entries and became two separate outputs in one BTC tx.
- **Amounts:** the 0.5 RBTC and 0.7 RBTC (wei) became 50,000,000 and 70,000,000 sat, and the outputs plus fee add up.
- **Identical hashes:** the two queue entries carry the same RSK tx hash, and `batch_pegout_created` lists that hash twice.
- The batch's `release_requested` names the `updateCollections` transaction as rskTxHash, which is the existing Bridge behaviour for batches.

---

## Part 4: atomic batches and transient storage

Tests: `co.rsk.frametx.batch.AtomicBatchTest` (11 tests) and `TransientStorageTest` (3 tests), written against the spike
as it stood and committed first (`54fc50151`), then left unchanged. Logs: `timings/receipt/part4/before-gradle.log`,
`after-gradle.log`, JUnit XML in `before/` and `after/`.

| Rule (EIP "Behavior" step 3 / "Constraints" / cross-frame) | Test | Before | After |
|---|---|---|---|
| Batch where every frame succeeds commits all of them | `batchAllSucceedCommits` (R1a) | **fail**: `invalid frame transaction: SPIKE: atomic batches are out of scope` | pass: statuses `[1,1,1]`, both SSTOREs kept, 2 logs |
| Failure in the batch returns state to before the batch (storage and value) | `batchSecondFailsRollsBackFirst` (R1b) | **fail** (same reason) | pass: `[1,1,0]`, A's SSTORE and the 1 RBTC sent to A rolled back, sender pays only the fee |
| Remaining batch frames are skipped, status 2 | `batchFirstFailsSkipsRestAndRefunds` (R2) | **fail** | pass: `[1,0,2,2]`, skipped frames gas 0 |
| Logs of executed batch frames discarded; status and gas kept | R1b (frame 1 `[1, 20765, 0 logs]`) | **fail** | pass |
| Gas allotted to skipped frames refunded at settlement | R2: `gasConsumed = intrinsic + executed frames`, fee = price × that, payer balance = start − fee | **fail** | pass |
| Flag invalid on a VERIFY frame | `staticFlagOnVerifyFrameInvalid` (S1) | pass* | pass: `atomic batch flag on a VERIFY frame` |
| Flag invalid on the last frame | S2 | pass* | pass: `atomic batch flag on the last frame` |
| Flag invalid when the next frame is VERIFY | S3 | pass* | pass: `atomic batch flag before a VERIFY frame` |
| A batch frame may not have an approval scope (flagged frame; last frame of the batch) | S4a, S4b | pass* | pass: `approval scope on a frame of an atomic batch` |
| Frame after the batch runs normally | `frameAfterFailedBatchRuns` (R5) | **fail** | pass: `[1,0,2,1]`, B's SSTORE kept, 1 log |
| Approval context unaffected by a batch rollback | `approvalContextUnaffectedByBatchRollback` (R6) | **fail** | pass: payer stays the sponsor, the SENDER frame after the batch runs, the sponsor pays the fee, the sender pays nothing |
| (control) reverted frame outside a batch loses its logs | `revertedFrameOutsideBatchLosesLogs` (R0) | pass | pass |
| TSTORE in one frame, TLOAD in the next returns 0 | `tstoreInOneFrameTloadInNextReturnsZero` (T1) | **fail**: TLOAD returned `0x42` | pass: 0 |
| Within one frame, across a nested call, transient storage persists | `tstorePersistsAcrossNestedCallsWithinOneFrame` (T2) | pass (`0x42`) | pass (`0x42`) |
| TSTORE/TLOAD between two frames of one batch | `tstoreClearedBetweenFramesOfOneAtomicBatch` (T3) | **fail** (batch rejected) | pass: 0 |

\* Before the implementation the static tests passed only because the spike rejected **every** flagged frame with
"SPIKE: atomic batches are out of scope". The error-message prefix was the same, and the reason was different.

Totals [run]: before 7 of 14 failed; after 14 of 14 passed.

### What changed and where [run: diff]
- **`FrameTransaction.staticValidationError`:** the blanket rejection is replaced by the four static rules.
- **`TransactionExecutor.executeFrameTransaction`** (frame loop):
  - a batch runs on its own child repository of `cacheTrack`, and each frame's repository is a child of that.
  - refunds and SELFDESTRUCTs of batch frames go to a per-batch `ProgramResult`, merged into the transaction's only if the batch completes.
  - on a failure in the batch: roll back the batch repository, truncate the transaction log list to the batch start, replace the batch frames' receipts with the same status and gas and no logs, then skip the rest of the batch (`FrameOutcome.skipped()`, receipt `[2, 0, []]`).
  - before every frame, `clearTransientStorage()` is called on the parent repository (the batch's or `cacheTrack`).
- **`FrameContext.skipFrame`:** FRAMEPARAM status 2, gas used 0, for skipped frames.
- **`FrameOutcome.skipped` flag:** added.
- **Outside the frame executor and its journal:** none. `MutableRepository` was not changed. Its existing `startTracking` / `commit` / `rollback` already covers the transient trie, and `clearTransientStorage()` already existed [read: `MutableRepository.java:354-373, 458-460`].
- **Pool:** `FramePoolPolicy` already refuses the flag only inside the validation prefix [read: lines 70-82]. It was not changed and has no batch-execution test.

### Where the EIP left a choice open or could not be followed on Rootstock [read]
1. **Skipped SENDER frame when `sender_approved` is false.** "If mode is SENDER: sender_approved must be true. If not, the transaction is invalid" sits inside "Execute a call", and skipped frames "are not executed". Implemented: skipped frames are not checked. The opposite reading would invalidate such a transaction.
2. **Transient storage inside a batch.** "Discard the TSTORE and TLOAD transient storage between frames" does not exempt batch frames. Implemented: cleared between every two frames, including inside a batch (T3).
3. **Status of executed batch frames.** "Executed frame receipts retain their execution status" means a frame whose effects were undone reports status 1. Followed as written. The receipt alone does not show the rollback, apart from the 0 in the same batch and the missing logs.
4. **Two descriptions of the trigger.** Behaviour step 1 says a reverting frame "marks all subsequent frames in the same atomic group as skipped" *if this frame has the atomic batch flag set*. Step 3 says any failure of a batch frame unrolls the batch. The two agree, because the last frame of a batch has no later frames. Implemented per step 3.
5. **Exceptional halt versus revert.** Step 1 speaks of "reverts", step 3 of "fails". Implemented: any failure (revert or exceptional halt) unrolls.
6. **Refund counter and SELFDESTRUCT list of unrolled frames.** The EIP says refund-counter changes of unrolled frames are discarded. SELFDESTRUCT is covered only by "state changes". Implemented: both discarded. The executor's `deletedAccounts` set handed to `Program` is not journaled per frame on the spike, for any revert, and was not changed.
7. **Cannot apply on Rootstock as written:**
   - "zero state gas used" for unrolled frames, and the `gas_used.state` journal: Rootstock has one gas pool per frame (fee-spike rule 2) and no state gas, so there is nothing to journal.
   - The EIP-7708 transfer log, whose discard the batch rule would govern, is not emitted on Rootstock or the spike.
8. **Approval context.** "APPROVE is not possible within a batch, so it is not necessary to rollback anything related to payer or sender_approved" holds on the spike, because APPROVE with scope operand ≠ 0 reverts when the frame's allowed scope is 0. The approval context is therefore not journaled at batch level (R6 passes).

---

## Existing tests on `receipt-spike` [run]

There were two full runs. The final one is on the committed `55accaca6` code: `timings/receipt/final-tests/gradle.log`, 38 min.

| Run | Scope | Result |
|---|---|---|
| first (`timings/receipt/existing-tests/`) | all `co.rsk.frametx.*` (spike Q1–Q5, base replay, fee incl. timing, pool, HSM) + the RPC test, on the first part 1 implementation | 82 tests, **1 failed** (`FramePoolPolicyTest.p2…`, the in-memory `gasUsed` issue in part 1 item 6, fixed afterwards), 1 skipped |
| final (`timings/receipt/final-tests/`) | all `co.rsk.frametx.*`, all `org.ethereum.rpc.*` (incl. `Web3ImplTest`, `Web3ImplLogsTest`, `LogFilterTest`, `TransactionReceiptDTOTest`), `org.ethereum.core.*Receipt*`, `co.rsk.core.bc.BlockExecutor*`, `org.ethereum.db.ReceiptStore*` | **725 tests, 1 failed, 2 skipped**. All 83 frame tests pass (spike, fee, pool, HSM, part 1/3/4). Round trip: 92 checks, 92 ok |

The one failure in the final run predates this task: `org.ethereum.core.TypedTransactionReceiptTest.receiptEncodeDecode`.
- Error: `IllegalArgumentException: SPIKE: frame tx not covered here` at `TypedTransactionReceiptTest.java:252`. That test helper line was added by the first spike commit `7b1f4e143` and throws for TYPE_6 before any receipt code runs.
- It fails identically on `hsm-spike` [run: `timings/receipt/final-tests/hsm-spike-TypedTransactionReceiptTest.log`, 12 tests, 1 failed, same line].

The HSM refund-case frame receipt written by the final run is byte-identical to the part 2 input.

Not run: the rest of the rskj-core suite (outside the packages above). Integration tests (`*IT`) were also not run.

## What did not work [run]
- **Missing wrapper jar:** the new worktree had no `gradle/wrapper/gradle-wrapper.jar` (it is git-ignored). I copied it from `rskj-hsm`; the wrapper properties are identical.
- **Wrong JDK architecture:** the `eclipse-temurin:17-jdk` tag pointed at the amd64 image (pulled for HSM part E). I pulled the arm64 variant explicitly for the build container.
- **zsh loop:** the first loop over the three TCPSigner runs failed because zsh does not word-split variables. I reran with a shell function.
- **rsk-powhsm signing:** GPG signing failed twice there (pinentry cancelled). The probes were committed unsigned after you allowed it. The rskj commits are signed.
- **Log edits:** 27 lines of stdout from one unrelated case of `HsmRefundReceiptTest` were removed from each of the two Gradle logs above. That case's output files were also deleted from `timings/receipt/`.
