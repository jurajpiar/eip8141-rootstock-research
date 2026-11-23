# FIXES-FINDINGS: the prototype's known bugs fixed, then measured again

Task: `TASK-fixes.md`. Follows `CONFORMANCE-FINDINGS.md` and `RECEIPT-FINDINGS.md`. Statements are marked **[run]**
or **[read]**. Numbers only.

## Setup
- **Code:**
  - rskj worktree `rskj-fixes`, branch `fixes-spike`, from `conformance-spike` `bd99ca62f`;
  - one commit per item;
  - nothing under `co/rsk/peg` in main code changed [run: `git diff --stat bd99ca62f..fixes-spike`];
  - the conformance harness `ConformanceTest.java` was not touched [run: same diff].
- **Build:** podman `conf-jdk` (`eclipse-temurin:17-jdk` arm64, OpenJDK 17.0.21), `./gradlew` [run].
- **Unit tests:** run with `timings/fixes/runtest.sh`. Each new test class passed in full on its commit [run].

| Item | Commit | Main code changed | New tests |
|---|---|---|---|
| B1 missing opcodes | `ab86b1558` | `OpCode.java`, `OpCodes.java`, `VM.java`, `FrameContext.java` | `IntrospectionOpcodesTest` 19 |
| B2 approval context journaled | `0b472b776` | `FrameContext.java`, `Program.java` | `ApprovalJournalTest` 5 |
| B3 default code decision | `12a35ef2d` | `TransactionExecutor.java` | `DefaultCodeDecisionTest` 5 |
| B4 expiry frame rules | `e529bc9b4` | `FrameTransaction.java` | `ExpiryFrameConstraintsTest` 8 |
| B5 field bounds | `ccba95279` | `FrameTransaction.java` | `FieldBoundsTest` 5 |
| 6 state-gas introspection | `fbd1d1fe5` | `FrameContext.java` | `StateGasIntrospectionTest` 3 |
| 7 self-destruct list | `fc6ab70c2` | none: the behaviour already held; tests only | `SelfDestructRevertTest` 5 |

## Part 1: the five bugs

### B1: `FRAMEDATALOAD` 0xb1, `FRAMEDATACOPY` 0xb2, `SIGPARAM` 0xb4, `SIGDATACOPY` 0xb5 (`ab86b1558`)
- **What was wrong:** the four opcodes were not in `OpCode.java`, so they were invalid opcodes [read: conformance run].
- **What changed** [read: `VM.java` `doFRAMEDATALOAD`…`doSIGDATACOPY`, `FrameContext.frameData`/`sigParam`/`arbitrarySignatureBytes`/`loadWord`/`copyBytes`]:
  - **Gas:** 3 (`VERY_LOW_TIER`); `CALLDATACOPY` rules (3 + 3 per word + memory expansion, via `computeDataCopyGas`);
    2 (`BASE_TIER`); `CALLDATACOPY` rules.
  - **Semantics:** as `CALLDATALOAD` and `CALLDATACOPY` over the chosen frame's `data`, or the chosen `ARBITRARY`
    entry's `signature`, zero-filled past the end.
  - **`SIGPARAM`:** 0 is `resolved_signer`, 1 is `scheme`, 2 is `msg` (0 when empty), 3 is `len(signature)`.
  - **Exceptional halts:**
    - out-of-bounds frame or signature index;
    - an undefined `SIGPARAM` param;
    - `resolved_signer` of an `ARBITRARY` entry;
    - `len(signature)` of a non-`ARBITRARY` entry;
    - `SIGDATACOPY` of a non-`ARBITRARY` entry;
    - any of the four outside a frame transaction (`frameContextOrHalt`).
- **Classes:** A (introspection).
- **Tests:** `IntrospectionOpcodesTest` (19). Values, zero padding and every halt condition, the gas of each opcode
  (9, 21, 8 and 21 for the probe sequences), and all four halting in a legacy transaction [run: 19/19].

### B2: approval context journaled with call and creation reverts (`0b472b776`)
- **What was wrong:** `FrameContext` restored `payer` and `sender_approved` only when a frame failed
  (`enterFrame`/`exitFrame`) [read].
- **What changed:**
  - `FrameContext.checkpoint()`/`restore()`.
  - `Program` takes a checkpoint before each child call (`executeCode`) and creation (`createContract`). It restores
    it wherever that child's repository is rolled back: a failed child call, failed init code, or a failed code deposit
    (`hasInvalidCodePrefix`, `hasInsufficientGasForStorage`, `exceedsMaxContractSize`).
  - Atomic batches cannot carry approval scope (static rule), so nothing more is needed there [read].
- **Classes:** A.
- **Tests:** `ApprovalJournalTest` (5) [run: 5/5]:
  - an approval inside a call that a middle call reverts is discarded, so the transaction is invalid;
  - after that revert, the outer frame can approve;
  - an approval inside a creation whose init code reverts is discarded;
  - 2 controls.

  With the restore disabled, the 3 non-control tests fail [run].

### B3: default code decided from the target's own code (`12a35ef2d`)
- **What was wrong:** `runFrame` chose the default code when `getExecutionCode` (which follows a delegation)
  returned empty code [read].
- **What changed:** the default code runs when `frameTrack.getCode(target)` is empty. A delegated target whose
  delegated code is empty (a precompile or a codeless delegate) runs as empty code: success, no approval [read].
- **Classes:** A.
- **Tests:** `DefaultCodeDecisionTest` (5) [run: 5/5]:
  - VERIFY target delegated to the identity precompile, and to a codeless account: both valid;
  - control, codeless target: the default code reverts;
  - delegated target with real code still runs it;
  - a codeless sender still approves through the default code.

  Under the old rule, the 2 delegation tests fail [run].

### B4: expiry verifier frame rules (`e529bc9b4`)
- **What was wrong:** not checked [read].
- **What changed:** `staticValidationError` checks every VERIFY frame whose target is `EXPIRY_VERIFIER`
  (`0x81413f0c…ffff`) for `flags == 0`, `value == 0`, `limits.state == 0` and `len(data) == 8`, and allows at most one
  [read].
- **Classes:** A.
- **Tests:** `ExpiryFrameConstraintsTest` (8) [run: 8/8]:
  - each rule;
  - frames that are not expiry frames (a DEFAULT frame to the verifier, and expiry-shaped data to another target) are
    not constrained;
  - end to end with the verifier code at `EXPIRY_VERIFIER`.

### B5: field bounds (`ccba95279`)
- **What was wrong:** `nonce`, `max_fee` and `max_priority_fee_per_gas` had no upper bound [read].
- **What changed** [read]:
  - `staticValidationError`: `nonce < 2**64 - 1`, `max_fee < 2**256`, `max_priority_fee_per_gas < 2**256`, and
    `frame.value < 2**256` (also missing).
  - Decoder: `total_frame_gas < 2**64`, checked before the per-field `long` conversions, so it is reported as that
    rule.
- **Classes:** A.
- **Tests:** `FieldBoundsTest` (5): each bound at the value just below and at the bound; a two-frame encoding whose
  limits sum to 2**64 [run: 5/5].
- **Constraints asserts checked, and their state after this commit** [read: EIP §Constraints against
  `FrameTransaction.decode` and `staticValidationError`]:
  - **`chain_id < 2**256`:** enforced more strictly. The decoder requires one byte (unchanged, pre-existing).
  - **`nonce < 2**64 - 1`:** added.
  - **`max_fee < 2**256` and `max_priority_fee_per_gas < 2**256`:** added.
  - **`0 < len(frames) <= 64`:** already enforced.
  - **`len(sender) == 20`:** already enforced (decoder).
  - **Blob hash length and version:** a register row. Any blob hash is refused.
  - **Signature scheme, signer length and msg:** already enforced. P256 is a register row.
  - **Frame mode in (DEFAULT, VERIFY, SENDER), `flags < 8`, target empty or 20 bytes:** already enforced.
  - **`frame.value < 2**256`:** added.
  - **Value only in SENDER frames:** already enforced.
  - **`total_frame_gas < 2**64`:** added in the decoder. A single limit of 2**63 or more still fails the decoder's
    `long` conversion first. The transaction is invalid either way, and the 10,000,000 cap would also reject it.
  - **APPROVE_EXECUTION only with an empty target or `tx.sender`:** already enforced.
  - **The three atomic-batch rules:** already enforced.
  - **EIP-7825 cap:** a register row (Replaced: capped at the block gas limit).

## Part 2: two gaps from earlier notes

### 6. State-gas introspection values (`fbd1d1fe5`)
- **What changed** [read: `FrameContext.txParam`/`frameParam`, marked `ROOTSTOCK STAND-IN`]:
  - **`FRAMEPARAM` 0x09:** the frame's declared `limits.state`, also for the current frame.
  - **`FRAMEPARAM` 0x0b:** 0 for a completed frame; exceptional halt for the current or a later frame.
  - **`TXPARAM` 0x0c:** the current frame's declared `limits.state`.
- **Tests:** `StateGasIntrospectionTest` (3) [run: 3/3]:
  - values read from a completed frame and from the current frame (777, 123, 0 and 777);
  - 0x0b of the current frame halts;
  - 0x0b of a later frame halts.

### 7. Self-destruct list (`fc6ab70c2`, tests only)
- **Finding:** no code change was needed [read].
  - `runFrame` returns before merging the delete list when the frame reverts or halts.
  - Batch frames collect deletes into a per-batch `ProgramResult`, merged only when the batch completes.
  - The `deletedAccounts` set handed to `Program` is the block-level set of earlier transactions' deletions. It is
    used to refuse a contract creation at such an address (`Program.java:566`), never written during a transaction,
    and filled by `TransactionListExecutor.java:148` from the transaction's result. That result holds only the
    surviving self-destructs.
- **Tests:** `SelfDestructRevertTest` (5) [run: 5/5]:
  - control: self-destruct in a successful frame takes effect;
  - a frame that self-destructs (through a call) and then reverts: X keeps its code and balance, and the
    beneficiary gets 0;
  - the same with an exceptional halt;
  - a batch whose first frame self-destructs and whose terminator reverts;
  - a committed batch keeps the self-destruct.

## Part 3: measurements

### 3.1 Conformance harness on `fixes-spike`, same fixtures (`f6c11c6db`) [run]
Same harness, same 456 fixtures, same 21 adjustments, same classification script (`timings/conformance/harness/analyse.py`).
The only change to that script is one classification line, for the function added at the pull request head (3.3).
It does not touch the harness's comparison rules.
Output: `timings/fixes/results/`, `timings/fixes/cases.csv`, `timings/fixes/compare-f6c11c6db.txt`.

`fixes-spike` (`fc6ab70c2`):

| File | Cases | A | B | C | A+B ran | passed | of which adjusted | rejected (known rule) | differed | C: same / differ |
|---|---|---|---|---|---|---|---|---|---|---|
| admission_validity | 7 | 2 | 3 | 2 | 5 | 4 | 0 of 0 | 0 | 1 | 1 / 1 |
| approval_edges | 38 | 29 | 8 | 1 | 37 | 34 | 2 of 2 | 0 | 3 | 0 / 1 |
| approve_balance | 14 | 0 | 14 | 0 | 14 | 14 | 14 of 14 | 0 | 0 | 0 / 0 |
| blob_introspection | 3 | 0 | 0 | 3 | 0 | 0 | 0 of 0 | 0 | 0 | 0 / 3 |
| blob_limits | 4 | 0 | 0 | 4 | 0 | 0 | 0 of 0 | 0 | 0 | 2 / 2 |
| blob_network_wrapper | 1 | 0 | 0 | 1 | 0 | 0 | 0 of 0 | 0 | 0 | 1 / 0 |
| block_access_lists | 7 | 0 | 0 | 7 | 0 | 0 | 0 of 0 | 0 | 0 | 5 / 2 |
| contract_deployment | 6 | 6 | 0 | 0 | 6 | 0 | 0 of 0 | 0 | 6 | 0 / 0 |
| elided_signatures | 8 | 4 | 4 | 0 | 8 | 8 | 4 of 4 | 0 | 0 | 0 / 0 |
| expiry_verifier | 3 | 3 | 0 | 0 | 3 | 3 | 0 of 0 | 0 | 0 | 0 / 0 |
| fee_budget | 21 | 0 | 12 | 9 | 12 | 3 | 0 of 0 | 0 | 9 | 4 / 5 |
| fork_transition | 1 | 1 | 0 | 0 | 1 | 1 | 0 of 0 | 0 | 0 | 0 / 0 |
| frame_transactions | 28 | 28 | 0 | 0 | 28 | 28 | 0 of 0 | 0 | 0 | 0 / 0 |
| gas_settlement | 14 | 0 | 0 | 14 | 0 | 0 | 0 of 0 | 0 | 0 | 4 / 10 |
| introspection | 51 | 49 | 0 | 2 | 49 | 49 (7 vacuous) | 0 of 0 | 0 | 0 | 0 / 2 |
| state_gas | 15 | 0 | 0 | 15 | 0 | 0 | 0 of 0 | 0 | 0 | 9 / 6 |
| static_validity | 80 | 72 | 1 | 7 | 73 | 62 | 0 of 0 | 11 | 0 | 4 / 3 |
| target_resolution | 24 | 15 | 1 | 8 | 16 | 15 | 1 of 1 | 1 | 0 | 5 / 3 |
| transient_storage | 11 | 11 | 0 | 0 | 11 | 11 | 0 of 0 | 0 | 0 | 0 / 0 |
| value_transfer | 23 | 23 | 0 | 0 | 23 | 23 | 0 of 0 | 0 | 0 | 0 / 0 |
| verify_frame_static | 80 | 80 | 0 | 0 | 80 | 80 | 0 of 0 | 0 | 0 | 0 / 0 |
| warmth | 17 | 0 | 0 | 17 | 0 | 0 | 0 of 0 | 0 | 0 | 6 / 11 |
| **Total** | 456 | 323 | 43 | 90 | 366 | 335 (7 vacuous) | 21 of 21 | 12 | 19 | 41 / 49 |

For comparison, the totals row of the conformance run before the fixes:

| Run | Cases | A | B | C | A+B ran | passed | adjusted | rejected (known rule) | differed | C: same / differ |
|---|---|---|---|---|---|---|---|---|---|---|
| Conformance run (`bd99ca62f`) | 456 | 323 | 43 | 90 | 366 | 312 (7 vacuous) | 21 of 21 | 12 | 42 | 39 / 51 |

The 19 A/B cases that still differ are 13 known deviations and 6 unregistered ones (U1). None is left without a kind.

- **The 21 bug cases now pass, all 21:**
  - B1 ×12: `test_framedataload` ×4, `test_framedatacopy`, `test_sigparam` ×4, `test_sigparam_resolved_signer`,
    `test_sigdatacopy`, `test_txparam_sender_and_sig_hash`.
  - B2 ×2: `test_call_revert_above_approve_discards_the_approval` `middle_reverts` and `middle_reverts_outer_approves`.
  - B3 ×1: `test_verify_frame_delegated_to_precompile_target`.
  - B4 ×3: `test_expiry_verifier_constraints` `expiry_frame_with_flags`, `with_state_gas`, `multiple_expiry_frames`.
  - B5 ×3: `test_invalid_tx_fields` `nonce_overflow`, `max_fee_overflow`, `priority_fee_overflow`.
- **Regressions:** none. No case that passed before fails now.
- **The 15 known-deviation cases:**
  - 13 are unchanged: `max_fee_zero`, `test_max_fee_boundary` `one_below`, `test_escrow` ×4, `test_gasprice`
    `no_blobs` ×4, and `test_approve_memory_expansion_gas` `one_short` ×3. Their differences are the same values as
    before.
  - The 2 introspection cases (`test_frameparam` `own_state_gas_limit` and `state_gas_limit`) changed from DIFF to
    PASS. `FRAMEPARAM` 0x09 now returns the declared `limits.state`, which is the value the fixture stores (0x30d40 and
    0x61a80). Before, the frame halted.
- **The 6 unregistered-deviation cases** (`test_expiry_verifier_deployment`) are unchanged: the verifier's nonce is
  0 against 1 (U1, base layer).
- **Class C:** 2 cases changed from DIFF to PASS: `test_same_frame_refill` and
  `test_refill_after_intermediate_modification`. Their probes read `TXPARAM` 0x0c or `FRAMEPARAM` 0x0b. These now
  return the stand-in values, which equal the stored values in these two cases. The other 7 class C cases whose probes
  halted before now run, but still differ in values (state gas used, gas numbers).
- **The 7 cases that passed only because an opcode was missing** (`test_introspection_halts`: `framedataload_frame_index_out_of_bounds`,
  `framedatacopy_frame_index_out_of_bounds`, `sigparam_undefined_copy_param` (param 4), `sigparam_undefined_param`
  (param 5), `sigparam_length_of_protocol_validated_entry`, `sigparam_signature_index_out_of_bounds`,
  `sigdatacopy_signature_index_out_of_bounds`) still pass.
  - **Why they now pass for the tested reason:** the opcodes exist and succeed in the 12 positive fixture cases. Each
    of these 7 hits exactly the halt condition its name gives, and a B1 unit test covers each condition: out-of-bounds
    frame (load, copy), out-of-bounds signature (param, copy), undefined param, protocol-validated length [read + run].
  - **What the harness cannot show:** the halt is raised with the same exception type as an invalid opcode
    (`Program.ExceptionHelper.invalidOpCode`, which is how the prototype signals every exceptional halt of these
    opcodes). The harness cannot tell the two apart from the outcome alone.

### 3.2 Earlier frame tests [run]
Same scope as the receipt task's final run, plus `org.ethereum.vm.*` and `co.rsk.vm.*`, because B1 and B2 touch
`VM`, `Program` and the opcode table. Log: `timings/fixes/frame-tests/gradle.log`; JUnit XML:
`timings/fixes/frame-tests/junit-xml/`; 29 min 30 s.

| Package group | Tests | Failed | Skipped |
|---|---|---|---|
| `co.rsk.frametx.*` (spike Q1–Q5, base replay, fee incl. timing, pool, HSM, receipt, batch, pegout, plus the 7 new `fixes` classes) | 134 | 0 | 2 |
| `org.ethereum.rpc.*` | 413 | 0 | 0 |
| `org.ethereum.core.*Receipt*` | 86 | 1 | 1 |
| `co.rsk.core.bc.BlockExecutor*` | 114 | 0 | 0 |
| `org.ethereum.db.ReceiptStore*` | 29 | 0 | 0 |
| `org.ethereum.vm.*` | 737 | 0 | 25 |
| `co.rsk.vm.*` | 279 | 0 | 5 |
| **Total** | **1,792** (123 classes) | **1** | **33** |

- **The one failure is not new:** `org.ethereum.core.TypedTransactionReceiptTest.receiptEncodeDecode`,
  `IllegalArgumentException: SPIKE: frame tx not covered here`. It is the same failure, on the same line, that
  RECEIPT-FINDINGS records on `receipt-spike` and `hsm-spike`.
- **Nothing that passed in the earlier frame-test runs fails now.** That covers the 83 frame tests of the receipt
  run, the 14 batch tests among them.
- **The 2 frame skips:**
  - `ConformanceTest` needs `CONF_FIXTURES`.
  - `FrameSigRatioTest` is skipped by its own environment condition, as before.
- **The VM packages have no baseline run** on `conformance-spike` to compare their 30 skips with. Their 1,016 tests
  ran with 0 failures.

### 3.3 Fixtures from the pull request's current head [run]
- **Pull request head on 2026-11-18:** still `4391c9570744f1a80b6ebda74f3dba52019133c8` (2026-11-18 20:23 +0100,
  "address EIP-8141 review comments"), one commit after `f6c11c6db`.
  - Filled with the same tooling, in a worktree `timings/fixes/execution-specs-head` with its own virtualenv:
    **459 fixtures, all filled, 5.8 s, no workaround.**
  - Checksums: `timings/fixes/fixtures-head-sha256.txt`; log: `timings/fixes/fill-head.log`. The reference hash
    `9bc38a36…` is unchanged.
- **Harness run:** on `fixes-spike`, with the same 21 adjustments regenerated from the new fixtures
  (`timings/fixes/head/`).
  - The adjusted pass failed at build level on the first attempt, as one did earlier in 3.1, and succeeded unchanged
    on the retry. The cause was not established.
  - Totals: 459 cases, A 326, B 43, C 90; A+B 369 ran, 338 passed (7 of them vacuous), 12 rejected, 19 differed.

**Differences from the `f6c11c6db` run** [run: `timings/fixes/fixture-diff-head.txt`, `timings/fixes/head/compare-vs-f6c11c6db.txt`]:
- **Cases added (3):** `test_default_code_refuses_explicit_digest_entry` `execution`, `execution_and_payment` and
  `payment`, class A.
  - Fixture: invalid, `TYPE_6_INVALID_FRAME_EXECUTION`.
  - Prototype: invalid, "VERIFY frame 0 failed" (twice) and "VERIFY frame 1 failed". The default code refuses an
    entry with an explicit `msg` (`sig.msg.length != 0`).
  - All 3 pass.
- **Cases removed:** none.
- **Cases whose expected result changed (4):** `test_refused_approval_charges_memory_expansion` `caller_not_target`,
  `payer_already_set`, `scope_beyond_mask` and `scope_not_allowed`.
  - The test now approves payment in a separate frame, from a funded payer contract `0x9c7c…a3e1` (code
    `PUSH1 1 PUSH1 0 PUSH1 0 APPROVE`). So the payer changes from the sender to that contract, the receipts have 3
    frames instead of 2, and the probe contracts' addresses change.
  - Prototype: valid, payer `0x9c7c…a3e1`, frame status `[1, 1, 1]`, storage equal. All 4 pass.
- **All other 452 cases:** the same outcome as in the `f6c11c6db` run.

**Reference implementation between `f6c11c6db` and `4391c9570`** [read: `git diff --stat` and the diff of `src/`]:
- **Files under `src/ethereum`:**
  - `forks/bogota/transactions/frame_transaction.py` (+2 / −2);
  - `forks/bogota/vm/gas.py` (+21);
  - `forks/bogota/vm/instructions/system.py` (+4 / −38).
- **Other files:** test tooling under `packages/testing/` (`transaction_types.py`, `opcodes.py`, `receipt_types.py`,
  `helpers.py`, and the fixture classes), two test files (`test_approval_edges.py`, `test_frame_transactions.py`),
  and CI configuration.
- **`APPROVE`:** no rule change. It is implemented in `vm/instructions/frame.py`, which is unchanged. The
  `system.py` change concerns `CALL` and `CREATE`, not `APPROVE`.
- **Gas: no rule change.**
  - `system.py` and `gas.py`: when a `CALL` or `CREATE` that was charged for creating an account fails, the refund of
    that charge used to pick between "the transaction's reservoir" and "the executing frame's state pool" in three
    places. Those three places now call one new function, `refund_state_gas`, which makes the same choice.
  - `frame_transaction.py`: the intrinsic cost counted calldata tokens by multiplying byte counts by
    `TX_DATA_TOKEN_STANDARD`. That constant is the gas price of a token, and it is 4 (`gas.py:149`). It now multiplies
    by the literal 4, so the result is unchanged.
  - The commit message gives the same account: "Both are 4, so the result is unchanged"; "the refund … now call the
    dispatcher".
- **Test changes:** the explicit-digest cases were added, and the caller check in the refused-`APPROVE`
  memory-expansion test was isolated.
- **The prototype was not changed to follow the newer commit.**
