<!-- Source: https://claude.ai/artifact/CMfnLeh3mwBjymgACso4i7 | exported 2026-11-23 | links to sibling docs point at local files -->

# Deviation register: EIP-8141 on Rootstock (WS2)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Findings in brief

- The register has 47 rows: the 45 counted here, and two added by the conformance run of 18 November (see that section). Rootstock takes 14 of the EIP's rules as written, adapts 12, replaces 8, drops 6, adds 1 and has no settled position on 4. Three of those four now have a proposed position (rows 12, 19 and 32). Row 36 is still unread.
- Most deviations trace to one cause: seven of the thirteen EIPs that EIP-8141 requires have no Rootstock counterpart.
- Five deviations are new in this pass. The one with consequences is the expiry verifier: the EIP's deployment transaction is invalid on Rootstock because of the block rule that caps the gas price at 100 times the minimum.
- Three rows touch what a user sees and so fall under the compatibility rule: the receipt shape (row 32), the missing transfer log (row 19), and the values returned by the state-gas introspection parameters (row 35). All three have positions in the receipts note (WS4) and the draft RSKIP, and their rows below state them.
- No recommendation from the fee, pool or Bridge notes changes.
- At the first pass 29 of the 45 positions were tested, 12 were read and 4 rested on inference or had not been examined. Atomic batches, transient storage and the introspection opcodes have been tested since.

## How to read the register

Each row is one rule of EIP-8141 at `dc5d5fa`, in the order of the specification, with Rootstock's position on it.

The test applied is the compatibility rule set for this project: a frame transaction should behave the same to the user on both chains, and the things that make the chains different can stay different. Gas numbers, fee destination and encodings may differ. What a wallet or contract can do, and what it observes, should not.

Categories:

- **Same**: the EIP's rule is taken as written.
- **Adapted**: the same rule with a Rootstock value or condition.
- **Replaced**: a different rule that serves the same purpose.
- **Dropped**: not available on Rootstock, at least at launch.
- **Added**: a Rootstock rule the EIP does not have.
- **Open**: no position yet.

Basis says what the position rests on: **tested** (run on the prototype or a node), **read** (in code or a specification), or **inferred**. "New" marks a row that no earlier note recorded.

## Register, part 1: format, signatures and default code

| # | EIP rule | Rootstock position | Category | Basis |
| --- | --- | --- | --- | --- |
| 1 | Transaction type `0x06` under EIP-2718 | Type `0x06` under RSKIP-543, which leaves it free | Same | Read, and tested in the spike |
| 2 | Payload `[chain_id, nonce, sender, frames, signatures, fees, blob_versioned_hashes]` | Same fields and RLP | Same | Tested |
| 3 | `fees = [max_fee, max_priority_fee_per_gas]`, with `max_fee` a total budget | Kept on the wire. Meaning adapted to Rootstock's base fee (row 24). | Adapted | Tested |
| 4 | `blob_versioned_hashes` may be non-empty | Must be empty. Non-empty is invalid until RSKIP-558. | Dropped | Read |
| 5 | At most 64 frames | Same. The pool's 128 kB size limit also applies. | Same | Read |
| 6 | Execution budget capped at 16,777,216 gas (EIP-7825) | Capped at the block gas limit (10,000,000), or the sublist limit under RSKIP-144 | Replaced | Partly tested |
| 7 | Modes DEFAULT, VERIFY, SENDER. Flags for approval scope and atomic batch. | Same | Same | Tested, including atomic batches since 18 November |
| 8 | secp256k1 signature, 2,800 gas | 3,000 gas, the cost of `ecrecover` on Rootstock | Adapted | Tested |
| 9 | P256 signature, 6,700 gas | Invalid. No RSKIP proposes a P256 precompile. | Dropped | Read |
| 10 | ARBITRARY signature, 100 gas | Same | Same | Inferred. Not measured. |
| 11 | Canonical signature hash, low-s rule, recovery id 0 or 1 | Same | Same | Tested |
| 12 | Expiry verifier frame, with the verifier deployed by a presigned legacy transaction at 1,000 gwei | The frame rule is kept, and its static rules are tested. The EIP's deployment transaction is invalid on Rootstock (see "New in this pass"). Proposed in the draft RSKIP: the activation installs the verifier's code at the EIP's address. | Open | Read. **New.** |
| 13 | Default code for accounts with no code: a secp256k1 signature at index 0 approves execution, at index 1 payment only | Same | Same | Tested |
| 14 | The EIP-3607 ban on senders with code does not apply to frame transactions | Same in consensus. The stage 1 pool refuses senders with code or a delegation. | Adapted | Tested |

## Register, part 2: execution, gas, receipts and opcodes

| # | EIP rule | Rootstock position | Category | Basis |
| --- | --- | --- | --- | --- |
| 15 | Nonce check and signature validation before any frame runs | Same | Same | Tested |
| 16 | Frame entry charges the target's warm or cold access (EIP-2929) | A flat 700 gas when the target is not the sender. Rootstock has no warm and cold accounting. | Replaced | Tested against `CALL`, cached state only |
| 17 | `caller` and `ORIGIN` are the sender in SENDER frames and the entry point `0xaa` otherwise | Same. In rskj the origin is read only by the `ORIGIN` opcode (`VM.java:694`), so nothing in the node assumes it is an EOA. | Same | Read. The origin check is new. |
| 18 | A value frame to a new account charges 183,600 state gas | A surcharge of 14,000 gas | Replaced | Measured state bytes. The value is a policy choice at 50%. |
| 19 | A value transfer emits the EIP-7708 transfer log | Proposed, 70%: no log at launch, and EIP-7708 for the whole chain in a separate RSKIP. Rootstock has no EIP-7708 today. | Open | Read. **New.** |
| 20 | A frame may target a precompile | Same, with three Bridge changes as a precondition | Adapted | Tested |
| 21 | A delegated target runs its EIP-7702 code | Same, through RSKIP-545 | Same | Read |
| 22 | VERIFY frames are static, and a failing one makes the transaction invalid | Same. On Rootstock that makes the block invalid, so block builders must evict such transactions. | Same | Tested |
| 23 | Atomic batches roll back together. Transient storage is cleared between frames. | Same | Same | Tested on 18 November: 14 of 14 rules pass after implementation, 7 failed before. Two points where the EIP's text leaves a choice open are fixed in the draft RSKIP, as Ethereum's reference implementation has them. |
| 24 | Fee budget: `max_cost` from the base fee and the tip, `GASPRICE` as a lower bound | The EIP's formula with base fee zero, valid when the resulting gas price is at least the block's minimum gas price. Lean, 65%. | Adapted | Both readings run in code |
| 25 | No ceiling on the price paid | The gas price must not exceed 100 times the block's minimum gas price, by a block validity rule (RSKIP-252). The pool applies 80 times. | Added | Read. **New** as a consensus rule: earlier notes recorded only the pool limit. |
| 26 | Two gas dimensions, with a separate state-gas pool per frame (EIP-8037) | One pool per frame. Both limits are accepted and added. | Replaced | Tested |
| 27 | Intrinsic cost: 12,000, plus 475 per frame, calldata, signatures and 6,000 per value frame | The same formula, with a floor equal to the legacy cost (21,000 plus calldata) applied before refunds | Adapted | Tested. 80%. |
| 28 | Calldata floor of 16 gas per token (EIP-7976) | None. Calldata stays at 16 and 4 gas per byte. | Dropped | Tested |
| 29 | Refund capped at one fifth of gas used | Capped at one half, as today | Replaced | Tested |
| 30 | Base fee burned, tip to the coinbase | The whole fee goes to REMASC. Nothing is burned. | Replaced | Tested |
| 31 | Blocks count gas in two dimensions and before refunds (EIP-7778) | One dimension, after refunds, as Rootstock does today (`TransactionExecutor.java:747`, `BlockExecutor.java:483`) | Replaced | Read. **New.** |
| 32 | Receipt `[cumulative_gas_used, payer, [frame receipts]]`, with no transaction-level status | A Rootstock layout with the legacy fields first and frame results appended (80%). Built and tested: the per-frame view is rebuilt in every case, and the PowHSM accepts it with two small firmware changes. | Open | Tested for the PowHSM |
| 33 | `APPROVE` at opcode `0xaa` | Same. The opcode has been free since Iris. | Same | Tested |
| 34 | `APPROVE` charges state gas when it creates the sender's account | No charge | Dropped | Tested |
| 35 | Introspection opcodes `0xb0` to `0xb5` | Same numbers and costs. All six are built and tested since 18 November. The three state-gas parameters return stand-in values (proposed, 70%): the declared state limit, zero used, and the declared limit as gas left. The blob count is always zero. | Adapted, part open | Not tested. The state-gas point is **new.** |
| 36 | Receipt and blob encodings in the peer-to-peer protocol | No message carrying receipts was found in rskj. Transaction and block messages are not yet read. | Open | Not read |

## Register, part 3: mempool and required EIPs

| # | EIP rule | Rootstock position | Category | Basis |
| --- | --- | --- | --- | --- |
| 37 | Four recognised validation prefixes | Stage 1 admits two: self-paid, and sponsored by a second account. Sender and payer must have no code. No deploy frame. | Adapted | Tested |
| 38 | Validation simulated under trace rules, up to 100,000 gas | Stage 1 runs no code at admission. Stage 2 would add read caps as well as a gas cap, because gas does not bound uncached reads on Rootstock. | Replaced | Read times measured on mainnet state |
| 39 | Canonical paymaster admitted by code match | Not in stage 1. Possible later without running arbitrary code. | Dropped for now | Read |
| 40 | A limit on pending transactions per non-canonical paymaster | At most 16 pending per sponsor | Adapted | Tested |
| 41 | Reserve each pending transaction's `max_fee` against the payer | Reserve `max_cost`, which is the amount actually debited and does not depend on the block under a zero base fee. This is lower than the EIP's figure. The pool note called it stricter, which was wrong. | Adapted | Tested |
| 42 | Replacement needs both fee fields raised by 10% | 40%, the node's existing bump | Adapted | Tested |
| 43 | One pending frame transaction per sender | One pending transaction of any type per frame sender | Adapted | Tested for frame transactions only |
| 44 | Block producers bound unpaid validation work | Evict a frame transaction whose validation fails during a block build | Same | Tested. rskj did not do this before. |
| 45 | Expiry-based eviction | Not applicable while expiry frames are outside stage 1 | Dropped for now | Read |

### EIPs that EIP-8141 requires

| EIP | Subject | On Rootstock | Rows |
| --- | --- | --- | --- |
| 2718 | Typed transactions | RSKIP-543, Draft, implemented in rskj PR #3558 | 1 |
| 1559 | Fee market | RSKIP-546, Draft, same PR, with the base fee treated as zero | 3, 24 |
| 7702 | Set code for EOAs | RSKIP-545, Draft, same PR | 14, 21 |
| 3607 | Reject senders with code | Cited by RSKIP-545 | 14 |
| 4844, 7594 | Blobs | RSKIP-558, Draft | 4 |
| 3529 | Refund reduction | No RSKIP. Rootstock keeps a cap of one half. | 29 |
| 2780 | Intrinsic gas reduction | No RSKIP | 18, 27 |
| 7976 | Calldata floor | No RSKIP | 28 |
| 8037 | State gas | No RSKIP. RSKIPs 240 and 244 are Rootstock's own, unadopted, answers to state growth. | 18, 26, 34, 35 |
| 7778 | Block gas accounting before refunds | No RSKIP | 31 |
| 7825 | Transaction gas cap | No RSKIP. The block limit is lower than the cap. | 6 |
| 7708 | Transfer logs | No RSKIP | 19 |
| 2929 (implied) | Warm and cold access | No RSKIP. RSKIP-239 repricing is Deferred. | 16 |

Of the thirteen required EIPs, six are covered by four Rootstock drafts and seven have none. The register replaces or drops the rules that depend on those seven.

## New in this pass

Five deviations were not in any earlier note. None changes a recommendation already made.

### The expiry verifier cannot be deployed the EIP's way (row 12)

The EIP deploys the expiry verifier with a presigned legacy transaction that has no chain ID and a gas price of 1,000 gwei, so that the contract lands at the same address on every chain. Rootstock accepts transactions with no chain ID (`Transaction.java:325`). It does not accept the price: a block is invalid if any transaction's gas price exceeds 100 times the block's minimum gas price (`BlockTxsMaxGasPriceRule`, RSKIP-252). The deployment would be valid only in a block whose minimum gas price is at least 10 gwei.

Measured on 18 November: the mainnet minimum gas price is 0.023696 gwei and has been flat for a year, so the ceiling is 2.37 gwei and the deployment transaction is invalid by a factor of about 420.

Options: install the verifier's code at the EIP's address as part of the activation, evaluate expiry frames natively with no contract, or leave expiry frames out. The first keeps the address and the code the same as on Ethereum, which is what a wallet would expect. Stage 1 of the pool already excludes expiry frames, so nothing is blocked today.

### The block price ceiling applies to frame transactions (row 25)

On Ethereum a transaction may overpay without limit. On Rootstock a gas price above 100 times the block's minimum makes the block invalid. For a frame transaction the price to compare must be defined, and the natural choice is the value `GASPRICE` returns. A wallet built for Ethereum that sets a generous priority fee could produce a transaction that is valid there and invalid here. Measured on 18 November: the block ceiling is 2.37 gwei and the pool's is 1.90 gwei. A tip of 1.5 gwei passes both and pays 63 times the minimum. A tip of 2 gwei is refused by the pool. Real transactions pay a median of 1.1 times the minimum, and none in the sample paid more than 53 times. The same applies to type 2 transactions under RSKIP-546, so this should be settled together with the base fee question.

### Block gas is counted after refunds, in one dimension (row 31)

The EIP counts a transaction toward the block limit before storage refunds and separately for execution and state. Rootstock counts gas limit minus gas left over, where the leftover includes the refund. Keeping Rootstock's rule is consistent with the single gas pool. The inclusion test becomes: the transaction's `max_gas` fits the gas remaining in the block, or in the sublist under RSKIP-144.

### No transfer log for value frames (row 19)

On Ethereum a value frame emits an EIP-7708 log, so indexers and wallets can follow native transfers made inside a frame transaction. Rootstock has no such log. This is visible to users of explorers and wallets, so it falls under the compatibility rule. Options: emit the log for frame transactions only, adopt EIP-7708 chain-wide in a separate RSKIP, or accept the difference and document it.

### State-gas introspection has no meaning under one pool (row 35)

`TXPARAM` `0x0C` (state gas left) and `FRAMEPARAM` `0x09` and `0x0B` (state gas limit and used) expose the second gas dimension to contracts. With one pool there is nothing to report. Account code written for Ethereum may read them, so they need defined values. A workable choice: the limit parameter returns the frame's declared `limits.state`, used returns zero, and left returns the declared limit. That keeps Ethereum-built code running, at the cost of reporting numbers that mean nothing here.

### Two smaller results

- The spike asked whether rskj assumes `ORIGIN` is an EOA. It does not: the origin address is read only by the opcode itself (row 17).
- The pool note described reserving `max_cost` as stricter than the EIP. It is looser, and still safe (row 41).

## Conformance run against Ethereum's tests, 18 November

Ethereum's draft reference implementation of EIP-8141 comes with a test suite (`ethereum/execution-specs` pull request 3936, at `f6c11c6db`). It targets exactly the EIP text this register is written against. All 456 of its fixtures were replayed on the prototype, comparing validity, storage, nonces, frame status, payer and logs, and ignoring balances, gas and encodings of state. Full record in `CONFORMANCE-FINDINGS.md`.

| Outcome | Cases |
| --- | --- |
| Behaviour cases that passed | 312 |
| Rejected by a known Rootstock rule (11 for P256, 1 for the 10,000,000 gas cap) | 12 |
| Differed, and explained | 42 |
| Out of scope: Ethereum-only gas rules, blobs, access lists | 90 |

Frame transactions re-encode byte for byte, and signatures verify under Ethereum's chain ID, so the signature hash is the same on both chains. Only 21 cases needed gas limits or fee fields adjusted before they could run.

### Two rows added

| # | Ethereum rule | Rootstock position | Category | Basis |
| --- | --- | --- | --- | --- |
| 46 | A contract created by a creation transaction starts with nonce 1 (EIP-161) | It starts with nonce 0. A contract created inside the EVM starts at 1 (RSKIP-125). | Existing chain difference | Tested, and read at `TransactionExecutor.java:910` |
| 47 | `CALL` keeps back one sixty-fourth of the remaining gas (EIP-150) | The callee can receive all of it | Existing chain difference | Tested, and read in `VM.java` |

Neither is in frame code, and both exist on Rootstock today. Row 47 matters for frames. Account or paymaster code written for Ethereum can forward all its gas to a call and rely on the retained sixty-fourth to continue if the callee runs out. On Rootstock the caller is left with nothing, so the frame fails where it would succeed on Ethereum. One test case shows exactly that. The RSKIP should state it as a known difference for authors of account code.

Row 46 affects frames only through the expiry verifier, whose account ends with a different nonce. Its code is the same.

### Differences that are known deviations

Fifteen cases differed in the first run for reasons already in this register: the base fee treated as zero (10), the state-gas introspection parameters (2) and the single gas pool (3). The introspection cases halted because the values proposed in the receipts note were not built.

**Rerun after fixes (18 November, branch `fixes-spike`).** Of the 366 behaviour cases, 335 pass, 12 are rejected by known Rootstock rules and 19 differ: base fee zero (10), single gas pool (3) and the contract nonce of row 46 (6). All 21 bug cases pass and nothing regressed. The introspection stand-ins are built and both of their cases pass. Against the pull request's newer head `4391c9570` (459 fixtures) the three added and four changed cases pass, and the reference shows no rule change. Balances, gas figures, state roots and receipt bytes are still not compared.

### Prototype bugs found in the first run (all fixed)

Twenty-one cases failed in the first run because the prototype did not do what the EIP says. They were defects, not deviations, and all are fixed on `fixes-spike`. The table describes each bug as it was found.

| Bug | Cases |
| --- | --- |
| `FRAMEDATALOAD`, `FRAMEDATACOPY`, `SIGPARAM` and `SIGDATACOPY` are not implemented | 12 |
| An approval granted inside a call that is later reverted survives | 2 |
| Default code is chosen after following an EIP-7702 delegation, where the EIP decides from the target's own code | 1 |
| Expiry-frame shape rules (no flags, no state limit, one per transaction) are not checked | 3 |
| The nonce and fee field limits are not checked | 3 |

### Not exercised by this run

The pool, RPC, fork activation, block-level rules such as the price ceiling, and the Bridge. The pull request's later head `4391c9570` changes no rule (see the rerun above).

## Not yet read or not yet tested

| Item | State |
| --- | --- |
| Atomic batches (row 7, 23) | Done. Built and tested on 18 November, rollback included. |
| Transient storage cleared between frames (row 23) | Done. Built and tested on 18 November. |
| Introspection opcodes (row 35) | Done. All six opcodes are built and tested since 18 November. |
| ARBITRARY signature cost (row 10) | Taken from the EIP, not measured |
| Peer-to-peer messages for frame transactions and receipts (row 36) | Not read |
| RPC: receipt shape, derived status, gas estimation per frame | Not designed |
| Canonical paymaster code and its own deployment | Not read against Rootstock |
| The EIP's Rationale and worked examples | Skimmed for rules only |
| EIP-8141 changes after `dc5d5fa` | The EIP text was unchanged on 17 November, and Ethereum's reference implementation showed no rule change up to 18 November. Nothing later has been checked. |
| The texts of EIPs 2780, 7708, 7778, 7825, 7976 and 8037 | Read only as EIP-8141 quotes them |

## Sources

- EIP-8141 at `dc5d5fa`, read in full for rules: Specification, Mempool, Networking, Backwards Compatibility, Security Considerations
- rskj master `36e3780`: `TxGasPriceCap.java`, `BlockTxsMaxGasPriceRule.java`, `Transaction.java`, `TransactionExecutor.java`, `BlockExecutor.java`, `VM.java`, `OpCode.java`, `TxPendingValidator.java`
- RSKIPs repository at `09bc60d`, searched for each required EIP number
- Earlier notes in this project: [fee and gas](ws3-fee-and-gas-model.md), [mempool](ws5-mempool-and-dos-policy.md), [existing work and use cases](ws6-ws9-existing-work-and-use-cases.md), [Bridge audit](ws8-bridge-and-sender-identity-audit.md), and the spike results
