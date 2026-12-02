# Frame transactions on Rootstock: specification sheet

*Claude, an AI model, prepared this reference for implementers in research sessions directed by Juraj Piar. The [draft RSKIP](rskip-frame-transactions.md) takes precedence if the two documents differ. The research awaits independent technical review.*

The baseline is EIP-8141 at `ethereum/EIPs` commit `dc5d5fa`. For details omitted here, consult the draft RSKIP and the EIP rules it incorporates.

## Encodings

```
Transaction   0x06 || rlp([chain_id, nonce, sender, frames, signatures, fees, blob_versioned_hashes])
  frames      [[mode, flags, target, limits, value, data], ...]        at most 64
  limits      [execution, state]
  signatures  [[scheme, signer, msg, signature], ...]
  fees        [max_fee, max_priority_fee_per_gas]

Receipt       0x06 || rlp([empty, cumulative_gas_used, logs_bloom, logs, payer, frame_results])
  frame_results  [[status, gas_used, log_count], ...]
  logs           one flat list in frame order
  status         0 failed, 1 succeeded, 2 skipped in a failed batch
```

| Value | Meaning |
| --- | --- |
| mode 0, 1, 2 | DEFAULT (caller `0xaa`), VERIFY (static, caller `0xaa`), SENDER (caller is the sender) |
| flags bits 0 to 1 | Approval scope (0 for neither, 1 for payment, 2 for execution, 3 for both) |
| flags bit 2 (`0x4`) | Atomic batch with the next frame |
| scheme 0, 1 | ARBITRARY, SECP256K1. Scheme 2 (P256) is invalid on Rootstock. |

## Constants

| Constant | Value | Differs from the EIP |
| --- | --- | --- |
| `FRAME_TX_TYPE` | `0x06` | No |
| `ENTRY_POINT` | `address(0xaa)` | No |
| `MAX_FRAMES` | 64 | No |
| `FRAME_TX_INTRINSIC_COST` | 12,000 | No |
| `FRAME_TX_PER_FRAME_COST` | 475 | No |
| `TX_VALUE_COST` | 6,000 | No |
| Gas per SECP256K1 signature | 3,000 | Yes, 2,800 |
| Gas per ARBITRARY signature | 100 | No |
| `FRAME_ENTRY_GAS` | 700 | Yes, replaces warm or cold access |
| `NEW_ACCOUNT_SURCHARGE` | 14,000 | Yes, replaces 183,600 state gas |
| `TX_FLOOR_BASE` | 21,000 | Yes, new |
| Calldata | 16 gas per non-zero byte, 4 per zero byte | No calldata floor |
| Refund cap | One half of gas used before refunds | Yes, one fifth in the EIP |
| Gas cap per transaction | Block gas limit, or sublist limit under RSKIP-144 | Yes, 16,777,216 |
| `EXPIRY_VERIFIER` | `0x81413f0cF12e9b6a49B1D0439E081c577D57FfFf` | Same address. Installed at activation. |

## Formulas

```
frame gas pool    = limits.execution + limits.state

intrinsic_gas     = 12,000
                  + 475 * len(frames)
                  + calldata cost of frame data and signature fields
                    (raw bytes of a signature with empty msg all count as non-zero)
                  + 3,000 per SECP256K1 signature + 100 per ARBITRARY signature
                  + 6,000 per frame with value > 0 and a target that is set and is not the sender

max_gas           = intrinsic_gas + sum of all frame gas pools
floor_gas         = 21,000 + calldata cost of all frame data

gas_before_refund = max(max_gas - unused frame gas - gas of skipped frames, floor_gas)
refund            = min(refund_counter, gas_before_refund // 2)
gas_used          = gas_before_refund - refund

gas_price         = min(max_priority_fee_per_gas, max_fee // max_gas)       base fee is zero
max_cost          = min(max_priority_fee_per_gas * max_gas, max_fee)        debited at APPROVE
fee_paid          = min(max_priority_fee_per_gas * gas_used, max_cost)      to REMASC, nothing burned
payer refund      = max_cost - fee_paid
```

## Validity checks added or changed

A block cannot include a frame transaction if any of the conditions below holds. The price and available-space checks depend on the block under consideration. The EIP's other validity checks still apply.

| Check | Condition that prevents inclusion |
| --- | --- |
| Blobs | `blob_versioned_hashes` is not empty |
| Signature scheme | Any signature has scheme P256 |
| Gas cap | `max_gas` exceeds the block gas limit, or the sublist limit |
| Floor | `max_gas < floor_gas` |
| Minimum price | `gas_price` is below the block's minimum gas price |
| Price ceiling (block rule, RSKIP-252) | `gas_price` exceeds 100 times the block's minimum gas price |
| Block space | `max_gas` does not fit the gas remaining in the block or sublist |

## Charges at frame entry

| Order | Charge or check | When it applies |
| --- | --- | --- |
| 1 | `FRAME_ENTRY_GAS` (700) | When the resolved target differs from the sender. The frame halts exceptionally if its gas pool cannot cover the charge. |
| 2 | Balance check | The frame reverts if the caller's balance is below the frame's value. |
| 3 | `NEW_ACCOUNT_SURCHARGE` (14,000) | The value is not zero and the resolved target does not exist |

Transient storage is cleared before every frame. No transfer log is emitted. Creating the sender's account in `APPROVE` is free.

## Opcodes

| Opcode | Number | On Rootstock |
| --- | --- | --- |
| `APPROVE` | `0xaa` | As in the EIP. Rootstock previously assigned this opcode to `TXINDEX`, which was disabled at Iris. |
| `TXPARAM` | `0xb0` | As in the EIP, except `0x07` (blob count) returns 0 and `0x0C` (state gas left) returns the current frame's declared `limits.state` |
| `FRAMEDATALOAD` | `0xb1` | As in the EIP |
| `FRAMEDATACOPY` | `0xb2` | As in the EIP |
| `FRAMEPARAM` | `0xb3` | As in the EIP, with two changes. Parameter `0x09` returns the declared `limits.state`. Parameter `0x0B` returns 0 for a completed frame and halts exceptionally for the current or a later frame. |
| `SIGPARAM` | `0xb4` | As in the EIP |
| `SIGDATACOPY` | `0xb5` | As in the EIP |

`FRAMEPARAM 0x01` returns the declared `limits.execution`. If `limits.state` is positive, the frame's initial gas pool is larger than that value. `GAS` returns the gas remaining in the combined pool.

## Atomic batches

- A revert or exceptional halt in any frame rolls back the whole atomic batch.
- The receipt keeps the status and gas used for each frame that ran in the failed batch, but discards those frames' logs.
- Skipped frames have status 2, and their gas is returned at settlement.
- A skipped SENDER frame is not checked for sender approval.

## Bridge

| Call from a frame transaction | Result |
| --- | --- |
| `registerBtcTransaction`, flyover registration | Fails |
| `releaseBtc` with a SECP256K1 signature that recovers to the frame's caller | Satisfies the signature requirement. The caller restriction below also applies. |
| `releaseBtc` without such a signature | Rejected, value returned, reason logged |
| Peg-out from a caller with code or an RSKIP-545 delegation | Rejected, value returned |

The Bridge sees the frame's caller as sender, the frame's value as value, and the frame transaction's hash as the transaction hash.

## Existing Rootstock behaviour that account code will meet

- `CALL` forwards all remaining gas. It does not keep back one sixty-fourth.
- A contract created by a creation transaction starts with nonce 0.
- A block is invalid if any transaction's gas price exceeds 100 times the block's minimum gas price. The public pool rejects transactions priced above 80 times the minimum.
