---
rskip: (not assigned)
title: Frame Transactions
description: Adds the EIP-8141 frame transaction type, with gas, fees, receipts and Bridge rules adapted to Rootstock
status: Research draft, not submitted
purpose: Usa
author: To be decided. Drafted by Claude, an AI model, in research sessions directed by Juraj Piar.
layer: Core
complexity: 3
created: 2026-12-02
---

*This research draft awaits independent technical review. The [proposal analysis](frame-transactions-proposal-analysis.md) records the evidence, confidence estimates and open questions. The [specification sheet](frame-transactions-spec-sheet.md) summarises the constants and formulas. The [pool policy](frame-transactions-pool-policy.md) covers public transaction pool admission.*

## Abstract

This RSKIP proposes support for [EIP-8141 frame transactions](https://eips.ethereum.org/EIPS/eip-8141) on Rootstock. A frame transaction has type `0x06` and contains an ordered list of frames. Each frame is a call with a mode. A VERIFY frame runs validation code that can use a new opcode, `APPROVE`, to approve execution, payment or both. A SENDER frame runs as the transaction's sender. A DEFAULT frame runs as a fixed entry point address. The account that approves payment pays the fee and may be different from the sender.

The transaction format, signature hash, execution rules and opcodes are those of EIP-8141. Gas, fees, block gas accounting and the receipt encoding are adapted to Rootstock, because they rest on EIPs that Rootstock has not adopted. Three changes to the Bridge are required before activation.

## Motivation

A user who pays their own transaction fee needs RBTC to transfer a token. With an ordinary transaction from an externally owned account, the sender pays the fee and can make a single top-level call. Earlier proposals addressed aspects of these limits (RSKIPs 36, 37, 39, 138 and 167). RIF Relay provides sponsored fees through a separate wallet contract for each user.

Frame transactions let one account send a transaction while another pays the fee. A sender can group several calls into an atomic batch so that they succeed or fail together. An account can also use its own validation code to support key rotation, multiple signers or other signature schemes. Accounts with no code use built-in secp256k1 signature validation, so existing accounts can use frames without migrating.

Following EIP-8141 makes it easier to use Ethereum wallets and account contracts on Rootstock. The [proposal analysis](frame-transactions-proposal-analysis.md) describes the differences those applications may encounter.

## Specification

### Prerequisites

[RSKIP-543](https://github.com/rsksmart/RSKIPs/pull/708) (typed transactions), [RSKIP-546](https://github.com/rsksmart/RSKIPs/pull/709) (type 1 and type 2 formats) and [RSKIP-545](https://github.com/rsksmart/RSKIPs/pull/710) (setting code for externally owned accounts) MUST be active at or before the activation block of this RSKIP.

### Relation to EIP-8141

"The EIP" means EIP-8141 at commit `dc5d5fa` of `ethereum/EIPs` (1 November 2026). The EIP's Specification applies as written, except where this section states a different rule. The EIP's Mempool and Networking sections are not part of this RSKIP.

### Parameters

| Constant | Value | In the EIP |
| --- | --- | --- |
| `FRAME_TX_TYPE` | `0x06` | Same |
| `ENTRY_POINT` | `address(0xaa)` | Same |
| `MAX_FRAMES` | 64 | Same |
| `FRAME_TX_INTRINSIC_COST` | 12,000 | Same |
| `FRAME_TX_PER_FRAME_COST` | 475 | Same |
| `TX_VALUE_COST` | 6,000 | Same |
| Gas per `SECP256K1` signature | 3,000 | 2,800 |
| Gas per `ARBITRARY` signature | 100 | Same |
| `FRAME_ENTRY_GAS` | 700 | Warm or cold account access (EIP-2929) |
| `NEW_ACCOUNT_SURCHARGE` | 14,000 | 183,600 state gas |
| `TX_FLOOR_BASE` | 21,000 | None |
| Refund cap | One half of gas used before refunds | One fifth |
| Gas cap per transaction | The block gas limit, or the sublist limit under RSKIP-144 | 16,777,216 |
| `EXPIRY_VERIFIER` | `0x81413f0cF12e9b6a49B1D0439E081c577D57FfFf` | Same |

`FRAME_ENTRY_GAS`, `NEW_ACCOUNT_SURCHARGE` and `TX_FLOOR_BASE` are introduced by this RSKIP.

### Transaction format

The payload and its RLP encoding are the EIP's:

```
0x06 || rlp([chain_id, nonce, sender, frames, signatures, fees, blob_versioned_hashes])
frames     = [[mode, flags, target, limits, value, data], ...]
limits     = [execution, state]
signatures = [[scheme, signer, msg, signature], ...]
fees       = [max_fee, max_priority_fee_per_gas]
```

The EIP's static constraints apply, with three changes:

- `blob_versioned_hashes` MUST be empty. A transaction with a non-empty list is invalid.
- A signature with scheme `P256` (`0x2`) makes the transaction invalid. Rootstock has no P256 precompile.
- The EIP-7825 gas cap does not apply. Instead, `max_gas` (see Gas) MUST NOT exceed the block gas limit, or the sublist limit under RSKIP-144.

Schemes `ARBITRARY` (`0x0`) and `SECP256K1` (`0x1`) and the canonical signature hash are as in the EIP.

### Frame execution

Processing follows the EIP's Behavior section, with these changes:

- **Frame entry.** When a frame's resolved target is not the sender, `FRAME_ENTRY_GAS` is charged from the frame's gas at entry, before the balance check. A frame whose gas cannot cover the charge halts exceptionally. This replaces the EIP's warm or cold access charge.
- **New accounts.** If a frame's value is not zero and its resolved target does not exist, `NEW_ACCOUNT_SURCHARGE` is charged from the frame's gas after the balance check. This replaces the EIP's state-gas charge.
- **Transfer log.** No EIP-7708 log is emitted for a value transfer.
- **Sender creation.** No gas is charged when `APPROVE` creates the sender's account by incrementing its nonce.
- **Delegated targets.** A target with an RSKIP-545 delegation runs its delegated code, as a target with an EIP-7702 delegation does in the EIP.
- **Native contracts.** A frame invokes a precompile or a Rootstock native contract in the same way as an ordinary call. Additional rules apply to the [Bridge](#bridge).

A VERIFY frame that reverts or halts exceptionally makes the transaction invalid, as in the EIP. A block containing such a transaction is invalid.

Default code, `APPROVE` (`0xaa`) and atomic batches follow the EIP. On two points that the EIP leaves implicit, this RSKIP follows Ethereum's draft reference implementation.

- Any failure of a batch frame, whether a revert or an exceptional halt, rolls back the batch.
- A skipped SENDER frame is not checked for sender approval.

Opcode `0xaa` was `TXINDEX`, which RSKIP-191 disabled at the Iris upgrade.

### Introspection opcodes

`TXPARAM` (`0xb0`), `FRAMEDATALOAD` (`0xb1`), `FRAMEDATACOPY` (`0xb2`), `FRAMEPARAM` (`0xb3`), `SIGPARAM` (`0xb4`) and `SIGDATACOPY` (`0xb5`) have the EIP's operands, gas costs and halt conditions. Four parameters return fixed or stand-in values, because Rootstock has neither blobs nor state gas:

| Opcode and parameter | Returns |
| --- | --- |
| `TXPARAM 0x07`, blob count | 0 |
| `TXPARAM 0x0C`, state gas left | The current frame's declared `limits.state` |
| `FRAMEPARAM 0x09`, state-gas limit | The frame's declared `limits.state` |
| `FRAMEPARAM 0x0B`, state gas used | 0 for a completed frame. An exceptional halt for the current or a later frame, as in the EIP. |

### Expiry verifier

The expiry verifier frame follows the EIP's static rules. The EIP specifies a presigned legacy transaction that deploys the verifier contract at a gas price of 1,000 gwei. Under RSKIP-252, the ceiling is 100 times the including block's minimum gas price. The deployment transaction exceeded the [2.37 gwei ceiling measured on Rootstock mainnet on 18 November 2026](ws2-deviation-register.md#the-expiry-verifier-cannot-be-deployed-the-eips-way-row-12).

At the activation block, the EIP's runtime code is installed at `EXPIRY_VERIFIER` and the account's nonce is set to 1, so that the account matches the one on Ethereum.

### Gas

Rootstock has no state gas (EIP-8037), no warm and cold access prices (EIP-2929) and no calldata floor (EIP-7976). The EIP's gas accounting is replaced by the following.

A frame has one gas pool, equal to `limits.execution + limits.state`. Every charge inside the frame draws from it.

```
intrinsic_gas = FRAME_TX_INTRINSIC_COST
              + FRAME_TX_PER_FRAME_COST * len(frames)
              + calldata cost of frame data and signature fields   (16 gas per non-zero byte, 4 per zero byte)
              + signature gas                                      (3,000 per SECP256K1, 100 per ARBITRARY)
              + TX_VALUE_COST for each frame with value > 0 and a target that is set and is not the sender

max_gas   = intrinsic_gas + sum(limits.execution + limits.state over all frames)

floor_gas = TX_FLOOR_BASE + sum over all frame data bytes of (16 if non-zero else 4)
```

As in the EIP, the raw bytes of a signature with an empty `msg` are all priced as non-zero.

A transaction with `max_gas < floor_gas` is invalid. At settlement:

```
gas_before_refund = max(max_gas - gas left unused in frames - gas of skipped frames, floor_gas)
refund            = min(refund_counter, gas_before_refund // 2)
gas_used          = gas_before_refund - refund
```

### Fees

The base fee is zero, as in RSKIP-546. The EIP's fee formulas then reduce to:

```
gas_price = min(max_priority_fee_per_gas, max_fee // max_gas)
max_cost  = min(max_priority_fee_per_gas * max_gas, max_fee)
fee_paid  = min(max_priority_fee_per_gas * gas_used, max_cost)
```

- `GASPRICE` returns `gas_price`.
- A transaction is valid only if `gas_price` is at least the block's minimum gas price.
- RSKIP-252 applies to `gas_price`. A block is invalid if it contains a frame transaction whose `gas_price` exceeds 100 times the block's minimum gas price.
- The payer is debited `max_cost` when it approves payment and is refunded `max_cost - fee_paid` at settlement.
- `fee_paid` is distributed as existing transaction fees are, through REMASC. Nothing is burned.

### Block gas accounting

A block counts a frame transaction's `gas_used` in one dimension and after refunds, as it does for every transaction. A frame transaction may be included only if its `max_gas` fits the gas remaining in the block, or in the sublist under RSKIP-144. This replaces EIP-7778 and the EIP's two block limits.

### Receipts

```
0x06 || rlp([empty, cumulative_gas_used, logs_bloom, logs, payer, frame_results])
frame_results = [[status, gas_used, log_count], ...]
```

- `logs` is one flat list in frame order. A frame's own logs are the next `log_count` entries.
- `status` is 0 for failure, 1 for success and 2 for a frame skipped in a failed batch, as in the EIP.
- `gas_used` is one number per frame.
- The first field is empty. The EIP defines no status for the whole transaction, so none enters consensus.

The layout carries everything in the EIP's receipt except the split of gas used into execution and state. RPC rebuilds the EIP's per-frame view from these fields.

### Bridge

For a call made by a frame, the Bridge sees the frame's caller as the sender, the frame's `value` as the value, and the frame transaction's hash as the transaction hash. Three rules are added:

1. `registerBtcTransaction` and the flyover registration method fail when the top-level transaction is a frame transaction.
2. `releaseBtc` called from a frame is accepted only when the transaction carries a `SECP256K1` signature whose recovered address equals the frame's caller. Otherwise the call is rejected, the value is returned and a rejection reason is logged.
3. A peg-out from a caller that has code or an RSKIP-545 delegation is rejected, and the value is returned.

Firmware that accepts typed receipts MUST run on every federator's PowHSM before any typed transaction is activated. Rule 1 can be lifted once that firmware also accepts receipts of type `0x06`.

## Rationale

**Follow the EIP wherever Rootstock can.** Signing code and account contracts written for Ethereum then carry over. Each difference traces to an EIP that Rootstock has not adopted. Of the thirteen EIPs that EIP-8141 requires, six are covered by four Rootstock drafts and seven have no Rootstock counterpart.

**One gas pool.** Adopting state gas and the calldata floor for one transaction type would price the same operation two ways on one chain.

**Frame entry.** Entering a frame whose resolved target differs from the sender involves work comparable to a `CALL`. The entry charge of 700 gas matches the base cost of `CALL` on Rootstock.

**Legacy floor.** Rootstock has not repriced legacy transactions as EIP-2780 does. Without a floor, the same work would cost less through a frame transaction than through a legacy one.

**New-account surcharge.** A surcharge of 14,000 gas brings the cost of creating accounts in a batch of transfers to at least 21,000 gas per new account.

**Zero base fee.** It keeps rskj's existing price checks and matches RSKIP-546. A base fee equal to the block's minimum gas price would make a transaction's price depend on the block that includes it.

**Receipt layout.** The receipts root, the header bloom, log filters, the federation node and the PowHSM all work from a flat list of logs, and the PowHSM parses receipts to a fixed depth. The EIP's nested layout would need a flattening step in each of them.

**Refusing peg-in registration.** `registerBtcTransaction` is public, and a refunded peg-in makes the federation node pass the calling transaction's receipt to the PowHSM. Current firmware refuses a receipt of type `0x06`, and a refusal ends the federation node's process. Refusing the call is the smallest change that closes that path.

**No transfer log.** EIP-7708 applies to every value transfer on Ethereum. A log for frame transactions alone would be a third behaviour that indexers could not rely on. Adopting EIP-7708 for the whole chain belongs in its own RSKIP.

## Backwards Compatibility

Legacy transactions and the other typed transactions are unchanged. Opcode `0xaa` is reassigned from `TXINDEX`, disabled since Iris. Opcodes `0xb0` to `0xb5` were unassigned.

`ORIGIN` returns the frame's caller, which can be a contract or `ENTRY_POINT`. A contract that treats `tx.origin == msg.sender` as proof of an externally owned account loses that guarantee, as on Ethereum.

Software that decodes raw receipts must support the new `0x06` layout to read frame transaction receipts.

Account code written for Ethereum meets two existing Rootstock differences. `CALL` forwards all remaining gas and does not keep back one sixty-fourth (EIP-150). A contract created by a creation transaction starts with nonce 0.

## Security Considerations

- **Federation liveness.** Without the Bridge rules, one frame transaction that registers a refundable peg-in could put every federation node into an exit loop.
- **Unpaid validation.** A frame transaction pays only at `APPROVE`. On Rootstock a gas limit does not bound the time validation takes, because storage reads that miss the cache are not priced separately. The [pool policy](frame-transactions-pool-policy.md) admits only transactions whose validation runs no contract code.
- **Price ceiling.** Fee fields that are valid on Ethereum can make a transaction invalid on Rootstock. A wallet must keep `gas_price` at or below 100 times the minimum gas price.
- **Sender with code.** The EIP-3607 rule against senders with code is lifted for frame transactions only.
- **Parallel execution.** Under RSKIP-144, every sponsored transaction writes its payer's balance, so transactions that share a payer cannot run in parallel.

## Open points

These need a decision by another team or more evidence. The [proposal analysis](frame-transactions-proposal-analysis.md) gives the state of each.

1. Agreement with the RSKIP-546 authors on how to interpret the base fee.
2. Agreement with the Bridge team on the rules and the firmware schedule.
3. The value of `NEW_ACCOUNT_SURCHARGE`.
4. The receipt layout, and whether the bloom is stored or computed.
5. The stand-in values of the state-gas introspection parameters.
6. Transaction and block messages in the peer-to-peer protocol, which have not been examined.
7. The activation upgrade.

## References

- [EIP-8141: Frame Transaction](https://eips.ethereum.org/EIPS/eip-8141), at `ethereum/EIPs` commit `dc5d5fa`
- RSKIP-543, RSKIP-545, RSKIP-546, RSKIP-144, RSKIP-191, RSKIP-199, RSKIP-252
- EIPs 150, 2780, 2929, 3529, 3607, 7708, 7778, 7825, 7976 and 8037

### Copyright

Copyright and related rights waived via [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
