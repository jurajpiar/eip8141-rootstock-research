<!-- Source: https://claude.ai/artifact/K5wNtjSX5k13ypHKxg84NF | exported 2026-11-23 | links to sibling docs point at local files -->

# Draft RSKIP: Frame Transactions (EIP-8141 on Rootstock)

Nov 18, 2026 · @Shan Claudon

## Status of this draft

This is a first research draft for review inside the research team, then by rsk-core. It is not public and has no RSKIP number. It describes a design that exists as a prototype on local branches of rskj.

It follows EIP-8141 at commit `dc5d5fa` of `ethereum/EIPs` (1 November 2026). The EIP is a draft and still moving. Where this document says "the EIP", it means that commit.

The design goal, set at the start of the work: a frame transaction should behave the same to the user on Rootstock as on Ethereum. What already differs between the chains (gas and fee values, encodings, chain-specific contracts) stays different.

Every position below carries one of three marks:

- **Settled**: tested on the prototype or measured, and held at 80% or more.
- **Proposed**: a position with a reason, not yet tested, or held below 80%.
- **Open**: no position. A decision is needed, and the section says whose.

The evidence behind each position is in the workstream notes listed at the end, and every change of belief is recorded in the hypothesis log.

## Preamble

| Field | Value |
| --- | --- |
| RSKIP | Not assigned |
| Title | Frame Transactions |
| Status | Research draft |
| Type | Standards Track |
| Complexity | 3 |
| Requires | RSKIP-543 (typed transactions), RSKIP-546 (type 1 and type 2 formats), RSKIP-545 (set code for EOAs). All three are drafts, implemented together in rskj pull request 3558. |
| Follows | EIP-8141 at `dc5d5fa` |

## Abstract

This RSKIP adds a transaction type, `0x06`, made of an ordered list of frames. Each frame is a call with a mode. A VERIFY frame runs validation code that may approve the transaction's execution, its payment, or both, by executing a new opcode, `APPROVE`. A SENDER frame runs as the transaction's sender. A DEFAULT frame runs as a fixed entry point address. The account that approves payment pays the fee, and it need not be the sender.

An account with no code gets a built-in validation that checks a secp256k1 signature, so existing accounts can send frame transactions, have their fees paid by another account, and group several calls into one transaction that succeeds or fails as a whole.

The transaction format, signature hash, execution rules and opcodes are those of EIP-8141. Gas, fees, block accounting, the receipt encoding and the transaction pool policy are adapted to Rootstock. It is proposed that the Bridge refuse two of its methods when called from a frame transaction.

## Motivation

The decision to bring frame transactions to Rootstock is taken as given. This section records what they would provide and what the evidence says about each benefit, so that the design's priorities can be checked.

**Paying fees without holding RBTC.** A user needs RBTC to move any token. Measured on mainnet on 18 November 2026: among addresses with no contract code that received the most-transferred stablecoin in the previous year and still hold at least one token, 95 of 238 cannot pay for one transfer, and 91 hold no RBTC at all. Across the eight most-transferred tokens the share runs from 9% to 48%. The absolute numbers are small: those 95 addresses hold about 4,535 dollars between them.

Rootstock has proposed solutions to this before (RSKIPs 36, 138 and 167, all drafts) and has one deployed, RIF Relay, which requires each user to act through a separate wallet contract. RIF Relay's event appears 67 times in the chain's history, 56 of them on its documented hub. Frame transactions let the user's own account be the sender while another account pays, with no wallet contract and no relay hub.

**Grouping calls.** A frame transaction can carry several calls that succeed or fail together. Ten transfers cost 88,265 gas in one frame transaction against 210,000 as ten legacy transactions. The pattern this most obviously serves, approving a token and then using it, accounts for about 0.6% of mainnet transactions today, so the benefit is real per use and small in aggregate.

**Accounts with their own validation.** Validation code can implement key rotation, several signers, or other signature schemes. Rootstock drafts 37 and 39 aimed at this. On mainnet the only contract accounts in steady use are Safe multisigs, with about 1,000 executions a year. This draft admits such accounts in consensus and leaves them out of the public transaction pool at first.

**Staying compatible with Ethereum.** If Ethereum adopts EIP-8141, wallets and account contracts will be written for it. Tested against Ethereum's draft reference tests, the prototype already gives the same result in 312 of 366 behaviour cases, and the remaining differences are known.

## Specification, part 1: format, signatures and default code

Where a rule is not restated here, EIP-8141 at `dc5d5fa` applies as written.

### Activation

The rules take effect at a network upgrade block. RSKIP-543, RSKIP-546 and RSKIP-545 must be active at or before it. **Open:** which upgrade.

### Parameters

| Name | Value | EIP-8141 | Mark |
| --- | --- | --- | --- |
| `FRAME_TX_TYPE` | `0x06` | Same | Settled |
| `ENTRY_POINT` | `address(0xaa)` | Same | Settled |
| `MAX_FRAMES` | 64 | Same | Settled |
| `FRAME_TX_INTRINSIC_COST` | 12,000 | Same | Settled |
| `FRAME_TX_PER_FRAME_COST` | 475 | Same | Settled |
| secp256k1 signature gas | 3,000 | 2,800 | Settled |
| ARBITRARY signature gas | 100 | Same | Proposed (not measured) |
| `TX_VALUE_COST` per value frame | 6,000 | Same | Settled |
| Frame entry charge | 700 | Warm or cold access (EIP-2929) | Settled |
| New-account surcharge | 14,000 | 183,600 state gas | Proposed, 55% |
| Refund cap | One half of gas used | One fifth | Settled |
| Transaction gas cap | The block gas limit, or the sublist limit under RSKIP-144 | 16,777,216 | Settled |
| `EXPIRY_VERIFIER` | `0x81413f0cF12e9b6a49B1D0439E081c577D57FfFf` | Same | Proposed |

### Transaction format

The payload is the EIP's, with the same RLP encoding:

```
0x06 || rlp([chain_id, nonce, sender, frames, signatures, fees, blob_versioned_hashes])
frames     = [[mode, flags, target, limits, value, data], ...]
limits     = [execution, state]
signatures = [[scheme, signer, msg, signature], ...]
fees       = [max_fee, max_priority_fee_per_gas]
```

- `blob_versioned_hashes` MUST be empty. A non-empty list makes the transaction invalid. **Settled.**
- Both entries of `limits` are accepted. Their sum is the frame's gas limit (part 3). **Settled.**
- The static constraints of the EIP's Constraints section apply, with the gas cap replaced as in the table. **Settled.**

Tested: frame transactions built by Ethereum's test tooling decode and re-encode byte for byte on the prototype.

### Signatures

- Schemes `ARBITRARY` (`0x0`) and `SECP256K1` (`0x1`) are valid, with the EIP's rules: recovery id 0 or 1, low-s, and the canonical signature hash with elided signature bytes. **Settled.** The signature hash equals Ethereum's for the same transaction.
- Scheme `P256` (`0x2`) is invalid. Rootstock has no P256 verification precompile and no RSKIP proposes one. **Settled** as a present limit.

### Default code

As the EIP. Default code runs when the resolved target's own code hash is the empty hash. In a VERIFY frame it requires a secp256k1 signature by the target over the canonical hash, at index 0 when the frame may approve execution and at index 1 otherwise, and then approves the allowed scope. A target that carries an RSKIP-545 delegation runs the delegated code, even when that code is empty. **Settled.**

### Expiry verifier

The expiry verifier frame and its static rules are the EIP's. **Proposed.**

The EIP deploys the verifier contract with a presigned legacy transaction at a gas price of 1,000 gwei. That transaction is invalid on Rootstock: RSKIP-252 makes a block invalid if a gas price exceeds 100 times the block's minimum gas price, which on mainnet is 2.37 gwei. **Proposed:** the activation installs the EIP's runtime code at `EXPIRY_VERIFIER`, so the address and code match Ethereum's.

## Specification, part 2: execution

### Processing

As the EIP's Behavior section: check the nonce, validate every signature, then run the frames in order. **Settled**, with these Rootstock rules:

- **Frame entry.** When a frame's resolved target is not the sender, 700 gas is charged from the frame's gas at entry, before the balance check. This replaces the EIP's warm or cold access charge.
- **Caller and origin.** The caller is the sender in a SENDER frame and `ENTRY_POINT` in a DEFAULT or VERIFY frame. `ORIGIN` returns the frame's caller at every depth.
- **Value.** Only SENDER frames carry value. If the target account does not exist, the new-account surcharge is charged. No transfer log is emitted (see "Observable differences").
- **VERIFY frames** run as static calls. If one fails, the transaction is invalid. A block containing an invalid transaction is invalid, so block builders must drop such transactions.
- **Payer.** After all frames, a payer must have been set, or the transaction is invalid.
- **Transient storage** is cleared before every executed frame.

### `APPROVE` (`0xaa`)

As the EIP, including its scope rules and its failure cases. The payer is debited `max_cost` when it approves payment, and the sender's nonce is incremented then. No gas is charged when approval creates the sender's account. **Settled.**

The approval context (`payer`, `sender_approved`) is journalled with state. Reverting a call, a frame or an atomic batch restores it. **Settled.**

Opcode `0xaa` was `TXINDEX`, disabled by RSKIP-191 at Iris. Outside a frame transaction `APPROVE` halts exceptionally.

### Atomic batches

As the EIP. Its text leaves some points to the reader. This draft fixes them as follows, matching Ethereum's draft reference implementation. **Settled.**

- A skipped frame is not executed and is not checked for sender approval.
- Any failure of a batch frame, revert or exceptional halt, unrolls the batch.
- A frame that ran before the failure keeps its status and gas used in the receipt, with no logs.
- Gas allotted to skipped frames is returned at settlement.

### Introspection opcodes

`TXPARAM` (`0xb0`), `FRAMEDATALOAD` (`0xb1`), `FRAMEDATACOPY` (`0xb2`), `FRAMEPARAM` (`0xb3`), `SIGPARAM` (`0xb4`) and `SIGDATACOPY` (`0xb5`), with the EIP's operands, gas and halt conditions. **Settled.** Three values differ because Rootstock has one gas pool per frame. **Proposed, 70%:**

| Parameter | Returns |
| --- | --- |
| `FRAMEPARAM 0x09`, state-gas limit | The frame's declared `limits.state` |
| `FRAMEPARAM 0x0B`, state gas used | 0 for a completed frame |
| `TXPARAM 0x0C`, state gas left | The current frame's declared `limits.state` |

`TXPARAM 0x07`, the blob count, is always 0.

### Targets

- A frame may target a precompile or a Rootstock native contract, which is called as an ordinary call would call it. Part 4 covers the Bridge.
- A target with an RSKIP-545 delegation runs its delegated code.
- The EIP-3607 rule against senders with code does not apply to frame transactions.

## Specification, part 3: gas, fees, block accounting and receipts

### One gas dimension

Rootstock has no state gas (EIP-8037), no warm and cold access prices (EIP-2929) and no calldata floor (EIP-7976). A frame has one gas pool, equal to `limits.execution + limits.state`. `max_gas` is computed as in the EIP from the intrinsic cost and the frame limits. **Settled.**

- **Floor.** Gas used before refunds is at least the intrinsic gas of a legacy transaction carrying the same data. A transaction whose `max_gas` is below that floor is invalid. **Proposed, 85%.** Tested: `max_gas` 20,999 invalid, 21,000 valid.
- **Refunds** are capped at one half of gas used, as for every Rootstock transaction. **Settled.**
- **Sender creation** by `APPROVE` is free. **Settled.**
- **New accounts.** A value frame to an account that does not exist pays 14,000 on top of `TX_VALUE_COST`. With that figure a batch never creates accounts for less than 21,000 each. The value is a policy choice; timing showed no cost difference between new and existing accounts. **Proposed, 55%.**

### Fees

**Proposed, 65%; needs agreement with the authors of RSKIP-546.** The base fee is zero, as RSKIP-546 has it for type 2 transactions.

```
gas_price = min(max_priority_fee_per_gas, max_fee // max_gas)
max_cost  = min(max_priority_fee_per_gas * max_gas, max_fee)
fee_paid  = min(max_priority_fee_per_gas * gas_used, max_cost)
```

- The transaction is valid only if `gas_price` is at least the block's minimum gas price.
- RSKIP-252 applies: a block is invalid if `gas_price` exceeds 100 times its minimum gas price. The compared price is the value `GASPRICE` returns. **Proposed.**
- The payer is debited `max_cost` at approval and refunded `max_cost - fee_paid` at settlement. `fee_paid` is distributed as existing transaction fees are.

The alternative reading, base fee equal to the block's minimum gas price, was built and tested first. It makes the price depend on the block and changes every reader of a transaction's gas price in rskj.

### Block accounting

A block counts a frame transaction's gas after refunds, in one dimension, as it does for every transaction. A frame transaction may be included only if `max_gas` fits the gas remaining in the block, or in the sublist under RSKIP-144. This replaces EIP-7778 and the two-dimensional block limit. **Settled.**

### Receipts

**Proposed, 80%.**

```
0x06 || rlp([empty, cumulative_gas_used, logs_bloom, logs, payer, frame_results])
frame_results = [[status, gas_used, log_count], ...]
```

- `logs` is one flat list in frame order. A frame's own logs are the next `log_count` entries.
- The first field is empty. The EIP defines no transaction-level status, so none enters consensus.
- The layout carries everything in the EIP's receipt except the split of gas used into execution and state.

Every receipt consumer in the node works from a flat log list: the receipts root, the header bloom, log filters, the federation node and the PowHSM. With this layout they need no flattening step. Tested: 92 of 92 round trips, and a mixed block needs no special case for log indexes, bloom or receipts root.

RPC presents the EIP's per-frame view rebuilt from these fields. `status` is reported as success when no frame failed, and `gasUsed` is derived from cumulative gas. Both are RPC conventions, outside consensus.

**Open:** whether to leave the bloom field empty and compute it from the logs. The bloom adds about 259 bytes to each receipt. Untested.

## Specification, part 4: the Bridge and native contracts

Every rule in this part is **Proposed** and needs review by the Bridge team.

### What the Bridge sees

For a call made by a frame, the Bridge sees the frame's EVM caller as the sender (the transaction sender in a SENDER frame, `ENTRY_POINT` otherwise), the frame's `value` as the value, and the frame transaction's hash as the transaction hash. Authorisation by sender address works unchanged.

### Three changes

1. **Peg-in registration.** `registerBtcTransaction` and the flyover registration methods fail when called from a frame transaction.
2. **Peg-out without a key.** `releaseBtc` derives the Bitcoin destination from the sender's public key. From a frame it is accepted only when the transaction carries a secp256k1 signature whose recovered address equals the frame's caller. The sender's signature counts and the payer's does not. Otherwise the call is rejected, the value is returned, and a new rejection reason is logged.
3. **Callers with code or a delegation.** The Bridge recognises a contract caller by an exact-class test for internal transactions, which a top-level frame call passes. An explicit test is added: a peg-out from a caller with code or an RSKIP-545 delegation is rejected with the value returned.

### Why registration is refused

`registerBtcTransaction` is public. A rejected peg-in that can be refunded creates a refund peg-out whose creation hash is the calling transaction's hash. The federation node fetches that transaction's receipt and passes it to the PowHSM. Tested on the firmware emulator and the federation node:

- Firmware 6.0.0 (unreleased) refuses a type `0x06` receipt. Release 5.6.3 refuses every typed receipt.
- Any refusal by the PowHSM on a signing call ends the federation node's process. It exits again on each restart while the peg-out waits.
- A peg-out that cannot be signed holds back older ones.

A firmware build with two small changes (accept the type byte, allow six fields) accepts the receipt layout of part 3. Once every federator runs such firmware, change 1 can be lifted.

### Preconditions and related work

- Firmware that accepts typed receipts must run on every federator before any typed transaction activates. This already holds for RSKIP-543 and RSKIP-546.
- Two peg-out frames in one transaction work on the unmodified Bridge. Both requests carry the same transaction hash. Tested.
- A peg-out method with an explicit Bitcoin destination is the lasting answer for contract accounts. It belongs in a separate RSKIP (RSKIP-690 is a draft in that direction).

### Other native contracts

Outside the Bridge, no native contract in rskj reads the sender's public key or assumes a signed top-level sender. They are called from frames as ordinary calls. Read, not tested.

## Transaction pool policy (not consensus)

A frame transaction pays only at `APPROVE`, so validation work done before approval is unpaid if approval never comes. On Rootstock a gas cap does not bound that work, because uncached storage reads are not priced separately. Uncached validation of a Safe on mainnet state took 57.5 ms, against 73 µs cached, for 1,600 gas.

### Stage 1

**Proposed for launch, 72%.** The public pool runs no contract code at admission. It admits a frame transaction only when all of these hold:

1. The frames start with a VERIFY frame for the sender approving execution and payment, or one VERIFY frame for the sender and one for the payer. No deploy frame, no expiry frame, no atomic flag in that prefix, no VERIFY frame after it.
2. Sender and payer have no code and no delegation.
3. The secp256k1 signatures verify: the sender's at index 0, a separate payer's at index 1.
4. The nonce is the sender's next, and the sender has no other pending transaction of any type.
5. The payer's balance covers `max_cost` after reservations for its other pending transactions, legacy ones included.
6. A payer that is not the sender has at most 16 pending sponsored transactions.
7. Existing limits hold: size, `max_gas` within the block or sublist limit, gas price between the minimum and 80 times the minimum.
8. Quota is charged to the payer as well as the sender.
9. The paying frame's gas limit covers the 700 entry charge.

A replacement needs the same sender and nonce and both fee fields raised by 40%. The payer may change. Pending frame transactions are revalidated after each block. When a payer cannot cover all of them, the pool keeps the highest-priced that fit.

Other frame transactions remain valid in blocks and reach miners by other routes. **Open:** whether miners have such a route today.

Tested on the prototype: rules 1 to 8 as first written, replacement and revalidation, with asserted rejection reasons. Rule 9 and the legacy-transaction parts of rules 4 and 5 were added after testing and are untested. Admission of a self-paying frame transaction took 0.93 times a legacy one, and a sponsored one 1.37 times.

### Miner rules

- A miner must evict a frame transaction whose validation fails during a block build. rskj today evicts only transactions that throw.
- The check that sender and payer are still codeless runs before execution, on the mining path used without RSKIP-144 as well.

### Stage 2

**Open.** Contract validation in the pool, traced, with a cap on trie reads as well as on gas. Not designed.

## Differences from EIP-8141 that users and developers can observe

The encoding of a frame transaction and its signature hash are the same as on Ethereum. A wallet or contract built for Ethereum will meet these differences:

| Area | Ethereum (EIP-8141) | Rootstock (this draft) | Who notices |
| --- | --- | --- | --- |
| P256 signatures | Valid | Transaction invalid | Passkey wallets |
| Blobs | Allowed | Hash list must be empty | None expected |
| Transaction gas cap | 16,777,216 | Block gas limit (10,000,000 on mainnet) | Large batches; 64 full frames do not fit |
| Gas prices | Warm and cold access, state gas, calldata floor | One pool per frame, flat 700 entry charge, legacy floor | Gas estimators |
| State-gas introspection | Live values | Declared limit, 0 used | Account code that meters state gas |
| Fees | Base fee burned, tip to proposer | Base fee zero; price must reach the block minimum and stay under 100 times it | Wallet fee logic; a generous tip can invalidate a transaction |
| Refund cap | One fifth | One half | Gas estimators |
| Value transfer log (EIP-7708) | Emitted | None | Explorers, indexers, wallets |
| Receipt | Per-frame nesting | Flat logs with per-frame results; RPC shows the per-frame view | Code that reads raw receipts |
| Gas forwarded by `CALL` | All but one 64th | All | Account code that relies on the retained gas |
| Nonce of a contract made by a creation transaction | 1 | 0 | Rarely anyone |
| Expiry verifier | Deployed by a presigned transaction | Installed at activation, same address and code | No one |
| Public pool | Contract validation within limits | Codeless sender and payer only | Smart accounts need another route to miners |
| Bridge | Not applicable | Peg-in registration refused from frames; peg-out needs a recoverable sender key | Bridge users with contract accounts |

The transfer log row is **Proposed, 70%**: no log at launch, and EIP-7708 for the whole chain in a separate RSKIP. A log for frame transactions alone would be a third behaviour that indexers could not rely on.

The last two base-layer rows (gas forwarding and creation nonce) are existing Rootstock behaviour, found by running Ethereum's tests. They are listed because frame transactions bring Ethereum-built account code to Rootstock.

## Rationale

**Follow the EIP wherever Rootstock can.** Transaction format, signature hash, opcodes, approval rules and batch rules are unchanged, so signing code and account contracts written for Ethereum carry over. Each difference traces to an EIP that Rootstock has not adopted. Of the thirteen EIPs that EIP-8141 requires, six are covered by four Rootstock drafts and seven have none.

**One gas pool.** Adopting state gas, access lists and the calldata floor for one transaction type would price the same operation two ways on one chain.

**Zero base fee.** It keeps every existing price check in rskj and matches RSKIP-546. Under the alternative, an Ethereum-built wallet that reads a base fee of zero from RPC would pay up to the minimum gas price more per gas than it intended (reasoned, not tested).

**Rootstock receipt layout.** Every consumer wants a flat log list, and the PowHSM parses receipts with a fixed depth limit. The EIP's nesting would add a flattening step to each consumer and a deeper parser to the firmware.

**Refuse peg-in registration from frames.** It is the smallest change that removes the path from a public method to a federation node exit. Lifting it later needs only firmware.

**Codeless pool first.** rskj's pool runs no code at admission today. Stage 1 keeps that property and still serves sponsored fees and batches for ordinary accounts.

## Backwards Compatibility

Legacy and other typed transactions are unchanged. Opcode `0xaa` is reassigned from `TXINDEX`, which has been disabled since Iris. Opcodes `0xb0` to `0xb5` were unassigned.

`ORIGIN` returns the frame's caller, which can be a contract or `ENTRY_POINT`. Contracts that treat `tx.origin == msg.sender` as proof of an externally owned account lose that guarantee, as on Ethereum. Inside rskj, only the `ORIGIN` opcode reads the origin address.

Receipt type `0x06` is new. Software that decodes raw receipts must learn it. RPC clients see the usual fields plus the payer and the per-frame results.

## Security Considerations

- **Federation liveness.** Part 4 describes it. Activation without the Bridge changes would let one transaction put every federation node into an exit loop.
- **Unpaid validation.** Stage 1 bounds it to signature checks. Measured: about 270 µs of unpaid work for one invalid sponsored transaction at block building.
- **Sponsor draining.** A sponsor that moves its funds invalidates at most 16 pending transactions.
- **Price ceiling.** A fee field that is safe on Ethereum can make a transaction invalid here. Wallets must cap the priority fee below 100 times the minimum gas price, and the pool applies 80.
- **Sender with code.** EIP-3607 is lifted for frame transactions only. A sender that gains a delegation after admission is dropped before execution (tested).
- **Parallel execution.** Under RSKIP-144 a sponsored transaction touches its payer's account, so transactions sharing a sponsor cannot run in parallel. Read, never run.

## Open questions

1. **Base fee.** Zero, as RSKIP-546, or the block's minimum gas price. For the RSKIP-546 authors.
2. **Bridge changes** in part 4. For the Bridge team, with the firmware schedule.
3. **New-account surcharge.** 14,000 is a policy figure.
4. **Receipt layout,** and whether the bloom is stored.
5. **Transfer log.** None at launch, or EIP-7708 for the whole chain first.
6. **ARBITRARY signature gas.** 100 is the EIP's figure, not measured here.
7. **Peer-to-peer messages.** Transaction and block messages have not been read for assumptions that a frame transaction breaks.
8. **RPC.** Per-frame gas estimation and the pending-state execution of frame transactions are not built.
9. **Miner route** for frame transactions that the public pool refuses, and stage 2 pool limits.
10. **Parallel execution** under RSKIP-144, not measured.
11. **Activation upgrade** and the order relative to RSKIP-543, 545 and 546.
12. **Canonical paymaster** code from the EIP and how it would be deployed. Not examined.
13. **Changes to the EIP** after `dc5d5fa`. Ethereum's draft reference showed no rule change up to 17 November 2026.

## Test evidence

All results come from a prototype on rskj pull request 3558, on local branches. None of it has been reviewed outside the research team.

- **Ethereum's tests.** 456 fixtures from the draft reference implementation of EIP-8141 (`ethereum/execution-specs` pull request 3936). Of 366 behaviour cases, 335 pass, 12 are rejected by the P256 and gas cap rules, and 19 differ. Thirteen of the 19 follow from the fee and gas positions in part 3. Six follow from the creation nonce. Ninety cases test Ethereum-only gas rules and were not compared. Balances, gas figures and state roots were not compared in any case.
- **Encoding.** Every frame transaction reached re-encodes byte for byte, and signatures verify, so the signature hash matches.
- **Receipts.** 92 of 92 round trips; accepted by the PowHSM emulator with two probe changes.
- **Bridge and federation.** Refund path, firmware refusal and node exit reproduced on regtest, the firmware emulator and the federation node. No real federator setup or device was used.
- **Pool.** Stage 1 rules, replacement and revalidation.
- **Fees and gas.** Gas tables reproduced; timings on an x86 machine with native secp256k1 and on mainnet state.

Not exercised by any test: fork activation, block validation rules for frame transactions, peer-to-peer propagation, RPC beyond receipts and logs.

## References

- EIP-8141, Frame Transaction, at ethereum/EIPs commit `dc5d5fa`.
- RSKIP-543 (typed transactions), RSKIP-546 (type 2 fees), RSKIP-545 (delegation), RSKIP-558, RSKIP-144, RSKIP-191, RSKIP-199, RSKIP-252, RSKIP-690.
- EIPs 7708, 7778, 7825, 7976, 8037, 2929, 3607, 150, 161.
- Internal notes: deviation register, Bridge and sender identity audit, pool policy, fee measurements, receipts and introspection, conformance results.
