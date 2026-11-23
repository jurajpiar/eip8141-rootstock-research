# CONFORMANCE-FINDINGS: Ethereum's EIP-8141 tests on the Rootstock prototype

Task: `TASK-conformance.md`. Every statement is marked **[run]** (measured in this task) or **[read]** (from source
or text). Numbers only; no interpretation of what the differences mean for the project.

## Setup

| Item | Value |
|---|---|
| execution-specs | `github.com/ethereum/execution-specs`, `pull/3936/head` fetched 2026-11-18. **Used: `f6c11c6dbcd2a5ef55bb12d2670bcedee9875981`** (2026-11-16, the commit the task names). The PR head had moved to `4391c9570` (2026-11-18 20:23 +0100, "address EIP-8141 review comments", 14 files, +191 / −135, including `vm/gas.py`, `vm/instructions/system.py`, `test_approval_edges.py`, `test_frame_transactions.py`); not used [run] |
| Reference hash | `spec.py:27` pins `EIPS/eip-8141.md` blob `9bc38a368881fa52e1a1a9970274e6511874d13f` [read] |
| Tooling | uv 0.13.9 installed in a virtualenv (`timings/conformance/.venv-uv`), Python 3.12.16, pytest 8.4.2, `fill` with the in-repo EELS t8n (`filling-transition-tool` 2.19.0); all in `timings/conformance/`, nothing system-wide [run] |
| Prototype | rskj worktree `rskj-conformance`, branch `conformance-spike` from `receipt-spike` `55accaca6`. Prototype code unchanged [run] |
| Build | podman `eclipse-temurin:17-jdk` arm64 (container `conf-jdk`), OpenJDK 17.0.21, `./gradlew` (online: dependencies downloaded, checked by rskj's `gradle/verification-metadata.xml`) [run] |
| Commit | `bd99ca62f` on `conformance-spike`: the harness `ConformanceTest.java` only [run] |

### Step 1: filling
- `uv run fill tests/bogota/eip8141_frame_transactions/ --fork Bogota -m blockchain_test -n 8`: **456 fixtures in 117
  JSON files, all filled, 3 s, no workaround needed** [run]. 449 are `for_bogota`, 7 are
  `for_amsterdamtobogotaattime15k` (`contract_deployment` 6, `fork_transition` 1). Checksums:
  `timings/conformance/fixtures-sha256.txt`; log: `timings/conformance/fill.log`.
- Fixtures per test file are in the table below ("Cases"). The tool skipped 318 `frame_tx` variants (a re-fill of
  each state test with its transaction rewritten as a frame transaction) because the transaction is already a frame
  transaction; `blob_limits` has the only 2 generated `frame_tx` variants [run].
- Blockchain-test fixtures carry the full pre-state, the block RLP with the encoded transactions, the receipts
  (with `payer` and `frameReceipts`) and the full post-state [run].
- Of the 127 test functions in the 22 files (the task's "about 137" is 127 at `f6c11c6db`), **117 produce blockchain
  fixtures and all ran**. The other 10 produce none [run]:
  - 8 `*_transaction` twins in `test_static_validity.py` (80 `transaction_test` cases). Each repeats its blockchain
    twin case for case, so they were not run separately.
  - 2 `test_get_blobs_*` in `test_blob_network_wrapper.py` (network API; class C, blobs).

### The harness [read: `ConformanceTest.java`]
For each fixture:
1. Load `pre` (balance, nonce, code, storage) into a fresh regtest `World`.
2. Decode every transaction from the block RLP with the prototype's own `FrameTransaction.decode`, and check the
   re-encoding is byte-identical.
3. Execute each with a real `TransactionExecutor` in a block with the fixture's number, timestamp and coinbase, and gas
   limit `min(fixture, 10,000,000)`.
4. Compare:
   - validity, per block;
   - storage of every account in `pre` ∪ `postState`, both directions;
   - nonce and code;
   - per-frame status and payer, against the fixture receipt;
   - logs per transaction and per frame, without EIP-7708 logs (address `0xff…fe`).

Harness choices:
- **Chain ID:** chain ID 1, the fixtures' own, set on the regtest `Constants` by reflection. No case had to be
  re-signed for the chain ID [run].
- **Fee rules:** `FrameFeePolicy.ROOTSTOCK_PROPOSAL_ZERO_BASE` (the register's rules: base fee zero, secp256k1 3,000,
  flat 700 entry, one pool, legacy floor, refund ½).
- **Minimum gas price:** 0. Every fixture's tip is 0, so a non-zero minimum would reject every case; with 0, the
  100× ceiling never binds.
- **Execution:** at executor level, not block import. Block-level rules (the 100× ceiling, block validation) are not
  exercised.
- **Ethereum system contracts:** code starting `CALLER PUSH20 0xff…fe EQ`. They are excluded from the post-state
  comparison: block processing writes them, not the transaction.
- **Fork activation:** not modelled. Frame transactions are active from block 0, also in the 7
  `AmsterdamToBogotaAtTime15k` fixtures.
- **Fixture validity is per block:** a block with `expectException` must be rejected, and the prototype must reject
  at least one of its transactions.

### Harness fixes (step 4, kind 4; not counted)
- **Block gas limit:** the first run used 10,000,000 for every block. `test_block_capacity_reservations` uses a
  200,000 gas block, so run 2 uses `min(fixture, 10,000,000)` and cumulative block gas [run].
- **Missing signing key:** one signer's key was not recovered (an account funded empty, then given a balance), so the
  key search was widened [run].

### Adjusted cases (gas limits and fee fields only, re-signed with the fill tooling's test keys)
Keys were recovered with the tooling's own derivation (`eoa_from_hash`, `TestPrivateKey`): `harness/recover_keys.py`.
Every SECP256K1 entry with an empty `msg` was re-signed over the new signature hash. Entries with an explicit `msg`
sign their own digest and were left as they were. The spec is `timings/conformance/adjust.json`, written by
`harness/make_adjustments.py` [run].

| Cases | Change | Before → after |
|---|---|---|
| `approve_balance` (14), `test_max_cost_collected_*` (2) | `max_fee` and `max_priority_fee_per_gas` both set to the fixture's `max_cost` M, computed with the reference (`validate_frame_transaction` → `max_gas`; `max_gas · base_fee + min(tip · max_gas, max_fee − max_gas · base_fee)`). The prototype's `max_cost = min(tip · max_gas, max_fee)` is then M; pre-state balances untouched | 7 DIFF_VALIDITY + 2 DIFF → 16 PASS |
| `test_elided_signature_priced_by_length` (4) | every frame's execution limit +100,000 (was `max_gas` 19,436–19,948 < 21,000 legacy floor) | 4 DIFF_VALIDITY → 4 PASS |
| `test_entry_charge_halt_unrolls_batch` (1) | frame 2 limits `[2,999, 400,000]` → `[699, 0]`, one below the flat 700 entry charge | DIFF → PASS; frame status `[1, 1, 0, 2]` as the fixture |
| tried and dropped: `test_approve_memory_expansion_gas` (6) | every frame's state limit → 0 | rejected by the legacy floor (`max_gas` 12,586–14,631 < 21,000) in all 6, so not used |

## Results per test file [run]

"Passed" counts cases whose compared results are all equal. "Rejected (known rule)" are A/B cases the prototype
rejects for a register rule; they are not counted as passed, even where the fixture also expects invalid. "Vacuous"
are passes where the fixture expects an exceptional halt and the prototype halts only because the opcode does not
exist.

| File | Cases | A | B | C | A+B ran | passed | adjusted (passed of) | rejected (known rule) | differed | C: same / differ |
|---|---|---|---|---|---|---|---|---|---|---|
| admission_validity | 7 | 2 | 3 | 2 | 5 | 4 | 0 | 0 | 1 | 1 / 1 |
| approval_edges | 38 | 29 | 8 | 1 | 37 | 34 | 2 of 2 | 0 | 3 | 0 / 1 |
| approve_balance | 14 | 0 | 14 | 0 | 14 | 14 | 14 of 14 | 0 | 0 | 0 / 0 |
| blob_introspection | 3 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 / 3 |
| blob_limits | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 2 / 2 |
| blob_network_wrapper | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 / 0 |
| block_access_lists | 7 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 5 / 2 |
| contract_deployment | 6 | 6 | 0 | 0 | 6 | 0 | 0 | 0 | 6 | 0 / 0 |
| elided_signatures | 8 | 4 | 4 | 0 | 8 | 8 | 4 of 4 | 0 | 0 | 0 / 0 |
| expiry_verifier | 3 | 3 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 / 0 |
| fee_budget | 21 | 0 | 12 | 9 | 12 | 3 | 0 | 0 | 9 | 4 / 5 |
| fork_transition | 1 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 / 0 |
| frame_transactions | 28 | 28 | 0 | 0 | 28 | 26 | 0 | 0 | 2 | 0 / 0 |
| gas_settlement | 14 | 0 | 0 | 14 | 0 | 0 | 0 | 0 | 0 | 4 / 10 |
| introspection | 51 | 49 | 0 | 2 | 49 | 35 (7 vacuous) | 0 | 0 | 14 | 0 / 2 |
| state_gas | 15 | 0 | 0 | 15 | 0 | 0 | 0 | 0 | 0 | 7 / 8 |
| static_validity | 80 | 72 | 1 | 7 | 73 | 56 | 0 | 11 | 6 | 4 / 3 |
| target_resolution | 24 | 15 | 1 | 8 | 16 | 14 | 1 of 1 | 1 | 1 | 5 / 3 |
| transient_storage | 11 | 11 | 0 | 0 | 11 | 11 | 0 | 0 | 0 | 0 / 0 |
| value_transfer | 23 | 23 | 0 | 0 | 23 | 23 | 0 | 0 | 0 | 0 / 0 |
| verify_frame_static | 80 | 80 | 0 | 0 | 80 | 80 | 0 | 0 | 0 | 0 / 0 |
| warmth | 17 | 0 | 0 | 17 | 0 | 0 | 0 | 0 | 0 | 6 / 11 |
| **Total** | **456** | **323** | **43** | **90** | **366** | **312** (7 vacuous) | **21 of 21** | **12** | **42** | **39 / 51** |

By function: 61 A, 16 B, 46 C (functions whose cases differ in kind are split per case). Per-case detail, with class,
outcome, adjustment, register row and explanation: `timings/conformance/cases.csv`. Raw results:
`results/run2-unadjusted.jsonl`, `results/run2-adjusted.jsonl` (`results/all-run1.jsonl` is run 1, before the
block gas limit fix).

Other observations [run]:
- **Encoding:** the fixtures hold 460 frame transactions; 19 of them carry blob hashes. The harness reached 454; the
  rest sit after an earlier invalid transaction in the same block. Of the 454:
  - 435 decode with the prototype's decoder and re-encode byte-identically;
  - 13 are refused for non-empty `blob_versioned_hashes` ("SPIKE: blob_versioned_hashes must be empty");
  - 5 make the decoder throw `ArithmeticException` (gas limits above 64 bits);
  - 1 is the 5-field network wrapper.

  Every signature in a transaction that reached signature checking verifies under the prototype's signature hash at
  chain ID 1; the failures are only the cases built to fail.
- **Same validity, different stage:** where the fixture expects an invalid transaction, the prototype sometimes
  rejects at a different stage:
  - `test_expiry_verifier_constraints` `expiry_data_empty|too_short|too_long`: the fixture rejects statically; on the
    prototype the verifier contract reverts, so the VERIFY frame fails.
  - `test_max_fee_checked_before_frames` `one_below`: the fixture rejects on the fee before any frame; on the
    prototype the VERIFY frame reverts, because with a zero base fee its fee check passes.
  - Five `frame_gas_*_overflow` / `above_64_bits` cases: the decoder throws `ArithmeticException` (`longValueExact`).

## Step 4: every difference, by kind

The 42 A/B cases that differ split into 21 bugs, 15 known deviations and 6 unregistered deviations.

### 1. Prototype bugs: 21 cases (the prototype does not do what EIP-8141 @ `dc5d5fa` says)

| # | Rule (EIP text) | Reference / fixture | Prototype | Cases |
|---|---|---|---|---|
| B1 | `FRAMEDATALOAD` 0xb1, `FRAMEDATACOPY` 0xb2, `SIGPARAM` 0xb4, `SIGDATACOPY` 0xb5 (§Introspection) | defined | not in `OpCode.java` (only `TXPARAM` 0xb0 at line 643 and `FRAMEPARAM` 0xb3 at line 644) [read]; "Invalid operation code: opcode[b1/b2/b4/b5]", frame halts [run] | 12: `test_framedataload` ×4, `test_framedatacopy`, `test_sigparam` ×4, `test_sigparam_resolved_signer`, `test_sigdatacopy`, `test_txparam_sender_and_sig_hash` (its `msg` readback uses `SIGPARAM`). 7 `test_introspection_halts` cases pass only because of this (vacuous) |
| B2 | "the approval context (`payer`, `sender_approved`) [is] journaled alongside the state changes… Reverting a call, frame, or atomic batch restores all of them" (§Cross-frame interactions) | an approval inside a call that a middle call reverts is discarded | `FrameContext` snapshots `payer`/`sender_approved` only at frame entry (`enterFrame`/`exitFrame`) [read]. `middle_reverts`: valid (expected invalid); `middle_reverts_outer_approves`: invalid, "no payer approved the frame transaction" (expected valid; sender nonce 1 vs 2, slot 1 0 vs 1) [run] | 2: `test_call_revert_above_approve_discards_the_approval` |
| B3 | "if `resolved_target` code hash is empty… default code. Otherwise, if `resolved_target` uses an EIP-7702 delegation indicator, execute according to EIP-7702" (§Behavior) | a VERIFY target holding a designation to a precompile runs the (empty) delegated code; transaction valid | `runFrame` takes `getExecutionCode(frameTrack, target)`, which follows the delegation, and runs the default code when that is empty [read]; default code reverts → "VERIFY frame 1 failed" [run] | 1: `test_verify_frame_delegated_to_precompile_target` |
| B4 | Expiry verifier frame: `frame.flags == 0`, `frame.limits.state == 0`, at most one per transaction (§Expiry Verifier Frame) | invalid | not checked in `staticValidationError()` [read]; valid [run] | 3: `test_expiry_verifier_constraints` `expiry_frame_with_flags`, `expiry_frame_with_state_gas`, `multiple_expiry_frames` |
| B5 | `assert tx.nonce < 2**64 - 1`, `max_fee < 2**256`, `max_priority_fee_per_gas < 2**256` (§Constraints) | invalid (`NONCE_IS_MAX`, `GASPRICE_OVERFLOW`, `PRIORITY_OVERFLOW`) | not checked; the decoder reads them as `BigInteger` [read]; valid with nonce `0xffffffffffffffff` and fees `2**256` [run] | 3: `test_invalid_tx_fields` `nonce_overflow`, `max_fee_overflow`, `priority_fee_overflow` |

Not counted as differences, but related to B1: the prototype's `TXPARAM`/`FRAMEPARAM` halt on undefined
parameters by throwing an invalid-opcode exception, which matches the fixtures' expected exceptional halt [run].

### 2. Known deviations (register rows): 15 A/B cases differ, 12 rejected, and 51 class C cases differ

**A/B cases that differ:**
- **Adapted, base fee treated as zero:** 10 cases.
  - `test_admission_constraints` `max_fee_zero`: valid on the prototype.
  - `test_max_fee_boundary` `no_blobs-one_below`: valid.
  - `test_escrow` ×4: slot 0 is `0x5cdf96` against `0x82005a`–`0xdedc08`.
  - `test_gasprice` `no_blobs` ×4: `GASPRICE` is 5 against 7, 8 or 12.
- **Adapted, introspection state-gas parameters (proposed):** 2 cases, `test_frameparam` `own_state_gas_limit` and
  `state_gas_limit`. The prototype does not implement `FRAMEPARAM` 0x09 or 0x0b, or `TXPARAM` 0x0c.
  `FrameContext.txParam`/`frameParam` return null, so the frame halts [read + run]. The register's proposal (report
  the declared state limit) is not implemented.
- **Replaced, one gas pool per frame:** 3 cases, `test_approve_memory_expansion_gas` `one_short` ×3. These are valid
  on the prototype: the 400,000 state limit joins the pool, so one gas short of the execution budget is not short.
  The boundary is not transferable; see the dropped adjustment.

**Rejected by a known Rootstock rule:** 12 cases.
- **Dropped, P256:** 11 cases.
  - `test_signature_constraints` `p256_*` ×10. `p256_valid_entry` is invalid on the prototype (expected valid); the
    nine invalid variants are invalid on both, but the prototype rejects them for the scheme itself, "unsupported
    signature scheme 2".
  - `test_verify_frame_target_above_the_precompile_gap`: there is no `P256VERIFY` at 0x100, so the default code runs
    and reverts.
- **Replaced, execution budget capped at 10,000,000:** 1 case, `test_invalid_tx_fields` `frame_count_at_max`.
  64 frames give `max_gas` 32,046,760 > 10,000,000.

**Class C cases that differ:** 51, all on the register rows they test. Count by row: see the class C section.
Within them, three effects that are not just gas numbers:
- **`FRAMEPARAM` 0x0b and `TXPARAM` 0x0c halt:** these are the unimplemented state-gas parameters above. They fail
  the probing frame in 9 class C cases, for example `test_cross_frame_refill` (status `[1, 1, 0]` vs `[1, 1, 1]`)
  and `test_txparam_state_gas_left`.
- **Sender creation is free:** with no state gas for creating the sender, `test_sender_creation_shortfall_halts_payment_approval`
  becomes invalid (the first sponsor's approval succeeds, so the second's VERIFY frame fails). The two
  `test_approve_sender_creation_unaffordable` cases become valid.
- **No EIP-2929 delegate access charge:** `test_bal_unaffordable_designation_absent`'s frame succeeds on the
  prototype (status `[1, 1]` vs `[1, 0]`).

### 3. Unregistered deviations: 2 (neither is in the prototype's frame code)

| # | Rule | Ethereum reference | Prototype | Why | Cases |
|---|---|---|---|---|---|
| U1 | Nonce of a contract created by a top-level creation transaction | 1 (EIP-161) | 0. `TransactionExecutor.create()` creates the account without `increaseNonce` [read: `TransactionExecutor.java:910-917`]; contract creation inside the EVM does set it, under RSKIP125 [read: `Program.java:602-603`] | base-layer Rootstock behaviour, not part of EIP-8141. Seen because the expiry verifier is deployed with a keyless creation transaction | 6 A: `test_expiry_verifier_deployment` (all; only difference: verifier nonce 1 vs 0; the frame transaction that uses the verifier matches) |
| U2 | Gas forwarded by `CALL` | 63/64 rule (EIP-150): the caller keeps 1/64 | `calleeGas = min(remaining, specified)`, no 1/64 retention [read: `VM.java:1714-1725`] | base-layer Rootstock behaviour | 1 C: `test_warmth_from_inner_call` `child_halts`. `CALL(GAS, …)` to a halting child leaves the frame 0 gas, and its next `POP` runs out ("invokeGas[599300]… usedGas[599300]"); frame status `[1, 0, 1]` vs `[1, 1, 1]` [run] |

### 4. Harness or translation problems
Two, both fixed and rerun; not counted. See "Harness fixes".

### 5. Unclear
None among the A/B differences: all 42 have a kind [run: `harness/analyse.py`, "A/B differences without an
explanation: 0"].

## Class C (out of scope, counted only) [run]

| Register row | Cases | Differ | Functions |
|---|---|---|---|
| Replaced: frame entry flat 700, no EIP-2929 warm and cold | 23 | 13 | 10 |
| Replaced: one gas pool per frame, no EIP-8037 state gas | 21 | 12 | 15 |
| Dropped: blobs | 16 | 10 | 7 |
| Dropped: calldata floor (EIP-7976); Replaced: block gas after refunds (no EIP-7778) | 14 | 9 | 3 |
| EIP-7928 block access lists | 7 | 2 | 6 |
| Replaced: execution budget capped at 10,000,000 (EIP-7825 cap) | 3 | 2 | 2 |
| Dropped: state gas charged by APPROVE when it creates the sender | 3 | 3 | 2 |
| Replaced: whole fee to REMASC (base-fee burning) | 3 | 0 | 1 |
| **Total** | **90** | **51** | **46** |

## Reference implementation against the EIP text at `dc5d5fa`
- **[read] Text and reference agree** in the parts read:
  - `validate_frame_transaction` (`frame_transaction.py:607-749`) and `calculate_frame_transaction_intrinsic_cost`
    match §Constraints, §Expiry Verifier Frame and the §Gas Accounting formulas (`frame_tx_intrinsic_gas`,
    `calldata_floor_gas`, `max_gas`).
  - `calculate_frame_transaction_fees` (`frame_processing.py:192-218`) matches §Fee budget.
  - No rule in those functions is missing from the text.
- **Where the prototype reads the text differently:**
  - **Default code:** decided on the resolved code, after following a delegation, instead of the target's own code
    hash (B3).
  - **Approval context:** restored on frame failure only, not on a call revert (B2).
- **[read] The reference rejects these statically; the prototype does not:**
  - nonce or fee overflow (B5);
  - expiry-frame shape (B4). For the data length this is masked: the verifier contract reverts, so the transaction is
    still invalid.
- **Not compared:** the newer PR head `4391c9570` changes `vm/instructions/system.py` (APPROVE) and `vm/gas.py`. It
  was not used [run: `git diff --stat`].

## What could not be run, and why
- **Blobs:** 19 frame transactions carry blob hashes, which the prototype's decoder refuses (Dropped: blobs). The 8
  type 0x03 transactions in `blob_limits` are not handled by the harness. All are class C.
- **No blockchain fixtures:** the 8 `*_transaction` twins (covered by their blockchain twins) and the 2 `get_blobs`
  network tests.
- **Fork activation:** frame rules are active from genesis in the harness, so the "before fork" blocks of the 7
  transition fixtures are not a pre-fork test.
- **Block-level Rootstock rules:** the 100× gas price ceiling and block validation are not exercised. The harness runs
  transactions through the executor, with a minimum gas price of 0.
- **Not comparable as written (class B boundaries):**
  - `test_approve_memory_expansion_gas` `one_short` ×3: the adjustment was tried and dropped.
  - Boundary cases in class C (`one_gas_short`, `one_below`): counted only.

## Files
- `timings/conformance/`:
  - `harness/`: `ConformanceTest.java` (copy of the committed file), `recover_keys.py`, `make_adjustments.py`,
    `analyse.py`, `run.sh`;
  - `adjust.json`, `cases.csv`, `results/`, `fill.log`, `collect-blockchain.txt`, `fixtures-sha256.txt`;
  - `fixtures/` (33 MB) and the `execution-specs` clone with its virtualenvs; both are outside any git repository.
- `keys.json` (the tooling's public test keys) is regenerated by `run.sh` and deleted after each run.
