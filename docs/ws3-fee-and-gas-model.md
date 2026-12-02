<!-- Source: https://claude.ai/artifact/NenXLYiX19fTJdCWJfUQoe | exported 2026-11-23 | links to sibling docs point at local files -->

# Fee and gas model for frame transactions on Rootstock (WS3)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Proposal in brief

Keep the EIP's wire format and settlement flow, and replace the parts that depend on Ethereum's fee market and gas repricing with Rootstock's existing rules. These are proposals for review. The constants marked candidate need the measurements in the last section.

| Rule | Proposal | Confidence |
| --- | --- | --- |
| Fee fields | Keep `[max_fee, max_priority_fee_per_gas]` unchanged on the wire | High |
| Base fee | Open. Either zero, as in RSKIP-546, or the block's minimum gas price. Nothing is burned in either case. | Lean to zero, 65%. Both readings now run in code (the zero variant in the pool spike). The argument that an Ethereum wallet would overpay under the other reading is untested. |
| Payer charge | Debit `max_cost` inside `APPROVE`, refund the remainder to the payer at settlement | High, tested in the spike |
| Fee destination | Whole fee to REMASC, as for legacy transactions | High, tested in the spike |
| Gas dimensions | One pool per frame. Accept `limits = [execution, state]` and add the two. | High, tested |
| Intrinsic cost | EIP formula, with a transaction-level floor equal to the legacy cost | High, 85%. Timed against legacy with the native library. One series was bimodal, so a paired rerun is pending. |
| Frame entry | 700 gas when the target is not the sender, in place of the EIP-2929 access charge | High. Timed against `CALL` to the same targets. |
| New account from a value frame | Surcharge of 14,000 gas | Medium. Supported by state-growth bytes measured on mainnet state. |
| Calldata | 16 gas per non-zero byte and 4 per zero byte, as today. No calldata floor. | High |
| Refunds | Rootstock's existing cap of half the gas used | Medium |
| Transaction gas cap | Block gas limit, or the sublist limit once RSKIP-144 is active | High |
| Blobs | Non-empty `blob_versioned_hashes` is invalid | High |

## What EIP-8141 specifies

Read from the spec at ethereum/EIPs commit `dc5d5fa`, section Gas Accounting.

**Fee budget.** `max_fee` is a total in wei covering execution, state and blob gas. The amount collected from the payer on approval is `max_cost`:

```
required_max_fee = max_gas * base_fee_per_gas + blob_gas * blob_base_fee
max_priority_fee = min(max_priority_fee_per_gas * max_gas, max_fee - required_max_fee)
max_cost         = required_max_fee + max_priority_fee
```

The transaction is invalid if `max_fee < required_max_fee`. `GASPRICE` returns `base_fee_per_gas + max_priority_fee // max_gas`. At settlement the base fee part is burned, the priority part goes to the coinbase, and the rest of `max_cost` returns to the payer.

**Intrinsic gas.**

| Component | Gas |
| --- | --- |
| Base (`FRAME_TX_INTRINSIC_COST`) | 12,000 |
| Per frame (`FRAME_TX_PER_FRAME_COST`) | 475, of which 375 is for the receipt entry |
| Frame data and signature fields | 4 per token: 16 per non-zero byte, 4 per zero byte |
| Signature bytes elided from the signature hash | 16 per byte |
| Signature verification | 2,800 secp256k1, 6,700 P256, 100 arbitrary |
| Frame carrying value to a target other than the sender (`TX_VALUE_COST`) | 6,000 |

**Limits and floors.** `max_gas` is the intrinsic gas plus every frame's execution and state limits, or a calldata floor of 64 gas per byte if that is higher (EIP-7976). Intrinsic plus execution gas must fit `TX_MAX_GAS_LIMIT` of 16,777,216 (EIP-7825).

**Two gas dimensions.** Each frame has an execution pool and a state pool (EIP-8037). State growth, including account creation by a value frame or by `APPROVE`, is charged to the state pool. Blocks account for the two dimensions separately.

**Refunds.** Storage refunds accumulate across frames and are capped at one fifth of gas used (EIP-3529). The block counts execution gas before the refund (EIP-7778).

## What Rootstock does today

Read from rskj PR #3558 head `49db5f1` and the RSKIP PR heads.

| Topic | Current rule | Where |
| --- | --- | --- |
| Gas price | One price per transaction. Type 2 pays `maxPriorityFeePerGas`, and `maxFeePerGas` only has to be at least that. | RSKIP-546, PR #709 |
| Minimum gas price | Set in each block header, within a range of the parent's value. A block is invalid if any transaction's gas price is below it. | `TxsMinGasPriceRule`, `PrevMinGasPriceRule` |
| `BASEFEE` opcode | Returns the block's minimum gas price | `VM.doBASEFEE` (RSKIP-412) |
| `baseFeePerGas` in RPC | A constant once RSKIP-546 is active. The code comment elsewhere says the base fee is 0. | `BlockResultDTO` |
| Intrinsic gas | 21,000, or 53,000 for contract creation | `GasCost.TRANSACTION` |
| Calldata | 16 per non-zero byte, 4 per zero byte | `GasCost`, RSKIP-400 |
| Access list bytes | 80 gas per byte, contents ignored | RSKIP-546 |
| Account access | No warm or cold pricing. `CALL` 700, `BALANCE` 400, `SLOAD` 200. | `GasCost` |
| Value and new accounts | From code: 9,000 for a value call and 25,000 for a new account. A top-level transfer to a new account costs nothing beyond the 21,000. | `GasCost` |
| Signature recovery | `ecrecover` precompile costs 3,000. No P256 precompile found. | `PrecompiledContracts` |
| Charging | Sender is debited `gasLimit * gasPrice` before execution and refunded after | `TransactionExecutor` |
| Refund cap | Half of gas used | `TransactionExecutor.refundGas` |
| Fee destination | REMASC address, with payment postponed under parallel execution | `TransactionExecutor.finalization` |
| Per-transaction gas cap | Block gas limit (10,000,000 on mainnet today), or the sublist limit with RSKIP-144 and 351 | `TransactionExecutor.init` |

Rootstock already gives two different answers for the base fee: the opcode says it is the minimum gas price, and RSKIP-546 with the RPC treats it as zero.

## Mismatches

Most of the EIP's fee and gas rules rest on EIPs that Rootstock has not adopted. Calldata pricing is the one place where the two chains already agree.

| EIP-8141 rule | Depends on | Rootstock today | Effect if copied as written |
| --- | --- | --- | --- |
| Base fee, burned | EIP-1559 | No base fee market, no burn, miner-set minimum gas price | `required_max_fee` is undefined |
| Intrinsic base of 12,000 with value and signatures priced separately | EIP-2780 | Flat 21,000 | A contract call with no value costs 16,790, about 20% under legacy |
| Frame-entry access charge | EIP-2929 | No warm or cold pricing | Loading a frame's target is free |
| Execution and state pools | EIP-8037 | One gas pool, no state-growth pricing | Account creation by a value frame is free |
| Calldata floor of 64 gas per byte | EIP-7976 | No floor | Data-heavy frame transactions cost at least four times a legacy one |
| Refund cap of one fifth | EIP-3529 | Cap of one half | Refund behaviour differs between transaction types on one chain |
| Cap of 16,777,216 gas per transaction | EIP-7825 | Block gas limit of 10,000,000 | A valid transaction that fits no block |
| Block counts gas before refunds | EIP-7778 | Not adopted | Frame and legacy transactions fill blocks by different rules |
| P256 signature scheme | P256 precompile | Not found in rskj | Scheme cannot be validated |

## Proposed model

### Fee budget and the base fee

The base fee can be read two ways, and the choice is open. The first reading, tested on the branch, uses the EIP's formulas unchanged with the block's minimum gas price as the base fee and no blob term:

```
base             = block.minimumGasPrice
required_max_fee = max_gas * base
tip_total        = min(max_priority_fee_per_gas * max_gas, max_fee - required_max_fee)
max_cost         = required_max_fee + tip_total
gas_price        = base + tip_total // max_gas
```

The transaction is invalid if `max_fee < required_max_fee`. That one check replaces a separate minimum gas price rule, because `gas_price` can never fall below the block's minimum. `GASPRICE` returns `gas_price`, and `BASEFEE` already returns the minimum gas price.

Settlement also follows the EIP, with both parts credited to REMASC and nothing burned:

```
base_fee_paid     = gas_used * base
priority_fee_paid = min(max_priority_fee_per_gas * gas_used, max_cost - base_fee_paid)
payer_refund      = max_cost - base_fee_paid - priority_fee_paid
```

Two properties of this formula were confirmed by test and are easy to miss. `GASPRICE` is a lower bound on the price paid: the payer is charged up to `max_priority_fee_per_gas` for each unit of gas used, as long as the total stays within `max_cost`. And a tight `max_fee` does not mean a zero tip. With `max_fee` equal to `required_max_fee` and a 1 gwei priority fee, the payer was charged all of `max_cost`, 5.19 times the base-only fee. Only a zero priority fee gives a zero tip. Ethereum has the same behaviour. It matters to any sponsor that reimburses itself from `GASPRICE`, and it is a candidate for feedback to the EIP authors.

This model has a cost inside rskj. The price of a frame transaction now depends on the block that includes it, while rskj asks a transaction for one `getGasPrice()` in the pool validators, the miner's ordering, the gas price ceiling and RPC. The follow-up branch bound the block's minimum gas price onto the transaction object. That works in a block, and it is unsound for pending transactions: unbound, the transaction reports its cap, and the pool's maximum-price check would reject a generous `max_fee`. A sound version passes the block's minimum gas price to every caller.

### The alternative: zero base fee

RSKIP-546 treats the base fee as zero for type 2. Applied to the EIP's formulas, that gives a price fixed by the transaction alone:

```
gas_price = min(max_priority_fee_per_gas, max_fee // max_gas)
max_cost  = min(max_priority_fee_per_gas * max_gas, max_fee)
fee_paid  = min(max_priority_fee_per_gas * gas_used, max_cost)
```

The transaction is valid if `gas_price` is at least the block's minimum gas price, which is the rule rskj already enforces.

|  | Minimum gas price as base fee | Zero base fee |
| --- | --- | --- |
| Price depends on the including block | Yes | No |
| Changes to rskj callers of `getGasPrice()` | Pool, miner ordering, price ceiling, RPC | None |
| Same reading as types 2 and 4 on Rootstock | No | Yes |
| Priority fee means a tip above a floor, as on Ethereum | Yes | No, it is the whole price |
| Wallet built for Ethereum, with RPC reporting a base fee of 0 as PR #3558 does | Valid, and charged up to the minimum gas price more per gas than it intended | Valid, charged what it intended |

The last row is reasoning from the formulas and has not been tested. Claude first leaned to the minimum gas price as base fee. The follow-up changed that: it costs more in rskj than expected, and it overcharges wallets unless RPC is also changed to report the minimum gas price as the base fee. Claude now leans to the zero base fee, at about 65%. The decision still belongs with the RSKIP-546 authors, since all typed transactions should read these fields one way.

### Charging the payer

The payer is debited `max_cost` when it calls `APPROVE` with payment scope, and receives `max_cost - gas_used * gas_price` at settlement. The balance check that rskj runs before execution moves into `APPROVE`. The spike tested this flow, including the REMASC credit. Fee payment stays postponed under parallel execution, as for legacy transactions.

### One gas pool per frame

A frame's pool is `limits.execution + limits.state`. Both fields stay on the wire and both are accepted. Requiring `limits.state` to be zero would reject transactions built by tooling written for Ethereum, and ignoring it would make the payer pre-fund gas that can never be spent. Receipts keep the two-field `gas_used` with the state part always zero.

### Intrinsic cost and the legacy floor

Keep the EIP's formula and constants, with two changes. Signature verification for secp256k1 costs 3,000, the price of the `ecrecover` precompile. And the transaction's gas before refunds is never less than what a legacy transaction with the same calldata would pay: 21,000 plus calldata.

The floor applies before refunds. Applied after them, as in the measurement branch, it takes back storage refunds on small transactions, which a legacy transaction keeps. A transaction whose `max_gas` is below the floor is invalid, otherwise the payer could be charged more than `max_cost`.

The floor exists because Rootstock has not repriced legacy transactions the way EIP-2780 does. Without it, the same work costs less through a frame transaction, and users would route around the legacy price. Raising the base constant to about 16,200 would achieve parity for the simplest case, but it makes every value transfer about 30% dearer than legacy.

### Frame entry and new accounts

Entering a frame whose target is not the sender costs 700 gas from that frame's pool. This stands in for the EIP-2929 access charge and matches what rskj charges for `CALL` and what RSKIP-545 charges to resolve a delegation. Measured entry time grows with the target's code size, about 2.4 ns per byte in memory. rskj's `CALL` has the same property at the same flat price, so the frame charge follows it.

A value frame whose target account does not exist pays a surcharge of 14,000 gas. The number comes from one requirement: a batch must never create accounts for less than the 21,000 each that legacy transactions pay. With up to 63 transfer frames that needs at least 13,563, rounded up. The cost is that a batch funding new accounts is slightly dearer than separate legacy transactions (8.7% for ten). Timing shows no extra work for a new account, so this is a state-growth policy and the measurements cannot confirm it.

A sponsored transaction creates its sender's account through the nonce increment in `APPROVE`, with no charge. That needs no surcharge: it creates one account per transaction, and the floor already makes that transaction cost at least 21,000.

### Worked costs

Computed from the formulas, excluding calldata and contract execution. A batch is one sender `VERIFY` frame plus one `SENDER` frame per transfer, with one secp256k1 signature.

| Shape | Legacy today | EIP constants as written | Proposal |
| --- | --- | --- | --- |
| Contract call, no value | 21,000 | 16,790 | 21,000 (floor binds, 17,690 before it) |
| Value transfer to an existing account | 21,000 | 22,790 | 23,690 |
| 10 transfers to existing accounts | 210,000 | 81,065 | 88,265 |
| 10 transfers to new accounts | 210,000 | 81,065 | 228,265 |

### Rules taken from Rootstock unchanged

- Refunds accumulate across frames and are capped at half of gas used.
- `max_gas` must fit the block gas limit, or the sublist limit once RSKIP-144 and 351 are active. No separate constant.
- No calldata floor, so `max_gas` is the intrinsic gas plus the frame pools.
- A non-empty `blob_versioned_hashes` makes the transaction invalid.
- The P256 scheme is invalid until Rootstock has a P256 precompile.

## Open questions

| Question | Current position | What would settle it |
| --- | --- | --- |
| Minimum gas price as base fee, or zero base fee as in RSKIP-546? | Zero base fee, 65%. The other option works in a block but needs every price reader in rskj changed. | Agreement with the RSKIP-546 authors on one reading for types 2, 4 and 6 |
| Legacy floor, or a higher base constant? | Floor at 21,000, 90%. With the prototype defect fixed, a one-signature frame transaction takes 3 to 5% longer than a legacy one, so equal gas is right. | A paired measurement of the no-value call, which was too noisy in the rerun |
| Size of the new-account surcharge | 14,000, 65%. Two estimates agree in order: no-undercut gives at least 13,563, and state growth priced like a storage cell gives 9,000 to 12,600. | A policy call by rsk-core on state growth |
| 3,000 or 2,800 for secp256k1 verification | 3,000, 95%. Measured after the fix: 1.015 to 1.033 times an `ecrecover` call. | Settled |
| Frame entry at 700 | 700, 85%. A frame entry takes 0.66 to 0.93 times a `CALL` to the same target and pays more gas. Uncached reads and large code are under-priced across the whole rskj schedule, which frames inherit and do not worsen. | Whether rsk-core wants access and code-size pricing changed chain-wide |
| Add `limits.state` to the pool, or require zero | Add, 70%. Works in code. | Whether Ethereum tooling sets it for ordinary calls |
| Refund cap of one half or one fifth | One half, 70% | Whether rsk-core plans to adopt EIP-3529 |
| Are batches under-priced? | Not in time on cached state (0.19 times the time for 0.42 times the gas). Yes relative to legacy on uncached state, where time is about equal. | How often batch targets are uncached on a running node |
| Does a failed `VERIFY` frame cost the miner unpaid work? | Yes | Bounded by mempool policy in WS5, outside this note |

## Measurement results

Claude Code implemented the eight candidate rules on branch `fee-spike` and ran 11 tests, all passing. The full record is `FEE-FINDINGS.md` in the local rskj clone. The work is uncommitted at the time of writing.

The first runs used the pure-Java BouncyCastle secp256k1 on an aarch64 laptop. rskj nodes default to the native library (`crypto.library = "native"` in `reference.conf`), so a later run repeated the timings with the native library on an amd64 server. Both sets are below. Where they disagree, the native figures describe a real node.

| Measurement | Result |
| --- | --- |
| Gas table | All eight computed values in Worked costs reproduced exactly |
| One-signature frame transaction against legacy | 1.02 to 1.03 times the time. Without the floor it pays 0.80 times the gas. |
| Ten transfers in one frame transaction | 0.11 times the time of ten legacy transactions |
| Frame signature validation against `ecrecover` | 1.023 times, in both runs |
| Frame entry | About 3 microseconds for a codeless target and 27 for 10 kB of code |
| Value frame to a new account against an existing one | No measurable difference |
| Base fee rule | Boundary cases, the unmodified block rule, the REMASC credit through block import, `GASPRICE` and `BASEFEE` all pass. The postponed-payment path passes partly by inference. |
| Single pool and refunds | A frame with limits `[900, 800]` spends exactly 1,700. Refunds sum across frames and cap at half. |
| Sender with no account | Created by the nonce increment in `APPROVE`, uncharged |

A follow-up run on the same branch (HEAD `2039414e7`, 31 passing tests) implemented EIP settlement, the floor before refunds, and a block-bound `getGasPrice()`. It added these results.

| Check | Result |
| --- | --- |
| Settlement with roomy `max_fee` | Payer charged 1.06 gwei per gas while `GASPRICE` reads 0.31 gwei |
| Settlement with `max_fee` limiting the tip | Payer charged all of `max_cost`, no refund |
| Floor before refunds | Storage-clearing transactions end at 14,439 to 40,052 gas, below the floor where refunds allow, as legacy does |
| `max_gas` below the floor | 20,999 invalid, 21,000 valid |
| Floor with 100 non-zero and 100 zero data bytes | 23,000, as computed |
| Gas limit check | Compares against the sublist limit passed to the executor. Regtest cannot separate that from the block limit. |
| Timing without the coverage agent | About 20% faster in absolute terms. Every ratio and conclusion unchanged. |

Reading the code also showed that the pool's sender-balance check would reject sponsored senders, which belongs to the mempool work in WS5.

### Native secp256k1 on amd64

Run on a Hetzner virtual server (AMD EPYC-Milan, 2 vCPUs) with the node stopped, the native library asserted active, and no coverage agent. Two native runs agreed within 3% on 19 of 20 series. Medians in microseconds:

| Series | Native | BouncyCastle, same machine |
| --- | --- | --- |
| `ecrecover` precompile call | 73 | 545 |
| Legacy call, no value | 95 | 573 |
| Frame transaction, same call, at the 21,000 floor | 111 to 114 | 595 |
| Ten legacy transfers | 945 | 5,824 |
| Ten transfers in one frame transaction | 181 | 675 |
| Frame signature validation minus `ecrecover` | +15 to +17 | +10 |
| Entry to a 10 kB target minus a codeless one | +16 to +17 | +18 |
| Value frame to a new account minus an existing one | -1 to -3 | -4 |

Three costs stand out, each about 15 to 17 microseconds and each nearly the same under both libraries: the fixed overhead of a frame transaction over a legacy one, the overhead of frame signature validation over `ecrecover`, and loading 10 kB of code.

**What these mean in gas depends on the yardstick.** rskj's own prices are not consistent with each other in time. An `ecrecover` call buys 73 microseconds for 3,000 gas, about 24 ns per gas. A legacy transfer buys 95 microseconds for 21,000 gas, about 4.5 ns per gas. So the same 17 microseconds is about 700 gas by the first measure and about 3,800 by the second. The run's own write-up used the legacy transfer, which is how it reached the conclusions that a flat 700 under-prices a 10 kB target five to six times and that the floor is 16 to 20% too low. Against `ecrecover`, 700 is almost exactly right for 10 kB and the floor is about 700 gas short. Neither yardstick is neutral. The transfer price pays for bytes and state as well as time.

What holds under every condition measured:

- A floor is needed. The frame transaction takes more time than the legacy one and would pay less without it.
- Batches are not under-priced in time. Ten transfers take 0.19 times the time of ten legacy transactions and pay 0.42 times the gas.
- A new account takes no longer than an existing one.
- 3,000 is closer than 2,800 for signature validation. Under native the measured cost is about 1.2 times `ecrecover`.

### Yardstick and CALL parity

A third run on the same server looked for a neutral yardstick, compared frame entry with `CALL` directly, and profiled the two overheads found above.

**There is no neutral yardstick.** Eight common opcode sequences were timed per unit of gas. They span 0.34 to 25.3 ns per gas, a factor of 75. `LOG1` and `SSTORE` are at the cheap end because their price covers receipts and state, and arithmetic and `KECCAK256` are at the dear end. Converting time into gas therefore gives whatever answer the chosen reference implies. The comparisons that mean something are like with like: frame entry against `CALL`, frame signature validation against `ecrecover`, a frame transaction against a legacy one.

**Frame entry against `CALL`, same targets.**

| Target code | `CALL`, microseconds | Frame entry, microseconds | Frame / `CALL` |
| --- | --- | --- | --- |
| None | 12.3 | 8.0 | 0.66 |
| 1 kB | 15.8 | 12.1 | 0.77 |
| 5 kB | 24.2 | 21.3 | 0.88 |
| 10 kB | 35.3 | 32.2 | 0.91 |
| 20 kB | 56.7 | 52.9 | 0.93 |

A frame entry takes no longer than a `CALL` to the same target, and both grow with code size at the same rate, about 2.2 ns per byte. In gas a frame pays more: 700 for entry plus 475 per frame, against about 728 for the `CALL`. So 700 is consistent with what Rootstock already charges, with some margin. The cost of loading large code is real and unpriced, and it is a property of `CALL` that frames share.

**The signature overhead was a defect in the prototype.** The spike asked the library for a compressed public key and then decompressed it in Java, which costs 13.2 microseconds. `ecrecover` and legacy sender recovery ask for the uncompressed key. The fix is one argument. With it applied and the timings rerun, frame signature validation takes 1.015 to 1.033 times an `ecrecover` call. The 1.2 ratio reported above was this defect. A test now fails if the ratio exceeds 1.10.

**The frame overhead was mostly the same defect.** Before the fix a one-signature frame transaction took about 19 microseconds longer than a legacy one. After it, the difference is 2.8 and 4.5 microseconds in two runs, which is 3% and 5%, measured on a value transfer. What remains is mainly the nested repository layer that lets each frame revert on its own, and some of that is inherent to frames. The same comparison on a call with no value, the case the floor applies to, was too noisy to use: one series in each run split into two clusters, giving anything from 2.5 microseconds faster to 7.5 slower. Ten transfers in one frame transaction now take 0.17 to 0.18 times the time of ten legacy transactions.

Figures earlier in this section that compare a frame transaction with a legacy one or with `ecrecover` predate the fix. Frame entry, code size, new-account and `CALL` comparisons are differences between two frame transactions, so the defect cancels in them.

### Disk-backed mainnet state

Run on a second server against a synced mainnet database (best block 9,419,533, 200 GB, on network-attached storage), opened read-only. The database was verified unchanged afterwards by size, modification times and a full file manifest. Nothing was executed on mainnet.

| Measurement | Cached | Not cached |
| --- | --- | --- |
| Account read | 13 to 19 microseconds | 12 to 15 milliseconds |
| Frame entry, codeless target | 22 to 24 microseconds | 7.2 to 7.4 milliseconds |
| Legacy call to the same kind of target | 115 to 120 microseconds | 8.0 milliseconds |
| Frame transaction with 63 value frames | 1.3 to 1.5 milliseconds | 0.71 to 0.75 seconds |

"Not cached" is a worst case: an empty rskj state cache, a dropped page cache and network storage. Within one batch the cost of a read fell from about 20 to 6 milliseconds as the upper trie levels filled the cache. A running node sits somewhere between the two columns.

**Frame entry.** Whether the target is cached decides the cost, by a factor of about 300. Code size barely matters. An uncached frame entry takes 0.90 times a whole uncached legacy call, which pays 21,000. This does not make 700 wrong for frames in particular. rskj charges 400 for `BALANCE` and 700 for `CALL`, each of which can force the same uncached read, so a contract loop already buys these reads for less than a frame does. The under-pricing of uncached reads belongs to the whole gas schedule, and Ethereum addressed the same problem with EIP-2929. The proposal keeps 700 for parity with `CALL` and records the finding for rsk-core. Where it bites hardest for frames is validation in the transaction pool, where a `VERIFY` frame that fails is never paid for. That is a constraint for WS5.

**Batches.** The earlier statement that batches are not under-priced holds for cached state only. Against uncached accounts, ten transfers in one frame transaction took about as long as ten legacy transactions and paid 0.42 times the gas. Per uncached account read, a batch pays about 8,800 gas, against 21,000 for a legacy transaction and 400 to 700 for a contract loop.

**New accounts.** Creating an account takes no longer than updating one, cached or not. Most bytes written are the trie path, which an update rewrites too. The permanent growth is 68 to 127 bytes per new account, against 113 bytes for a new storage cell. Priced as rskj prices a new storage cell over an update (15,000 gas), a new account is worth about 9,000 to 12,600 gas. The no-undercut argument gives at least 13,563. The 14,000 surcharge now has two independent supports of the same order.

**Signatures.** On this machine `ecrecover` took 67 microseconds and frame signature validation 1.23 times that, which replicates the first server.

## Sources

Read on 16 November 2026 at the pinned commits.

- [EIP-8141](https://github.com/ethereum/EIPs/blob/master/EIPS/eip-8141.md) at ethereum/EIPs `dc5d5fa`: Constants, Gas Accounting, Fee budget, Transaction settlement, Block-level gas accounting
- [rskj PR #3558](https://github.com/rsksmart/rskj/pull/3558) head `49db5f1`: `GasCost.java`, `Transaction.java`, `TransactionExecutor.java`, `TxsMinGasPriceRule.java`, `BlockResultDTO.java`, `PrecompiledContracts.java`
- [RSKIP-546, PR #709](https://github.com/rsksmart/RSKIPs/pull/709) head `a389ec2` and [RSKIP-545, PR #710](https://github.com/rsksmart/RSKIPs/pull/710) head `cf6ed30`
- Code spike on branch `frame-spike`, `SPIKE-FINDINGS.md`
- [Research plan](research-plan.md)

* Fee measurements on branch `fee-spike`, `FEE-FINDINGS.md` (two timing runs, 500 warm-up and 3,000 samples per series)

- Native timings on amd64: `FEE-FINDINGS.md`, section "Native secp256k1 (amd64)", branch `fee-spike`
- Disk-backed mainnet state: `FEE-FINDINGS-disk.md`, branch `fee-spike-disk` (commits `326489a7d`, `09b2848f0`)

* Yardstick and CALL parity: `FEE-FINDINGS-amd64.md`, branch `fee-spike-amd64` (commit `7019c1bab`)

- Rerun after the public-key fix: `FEE-FINDINGS-amd64.md`, section "After the public-key fix" (commit `330a82202`)
