<!-- Source: https://claude.ai/artifact/JC1MBz89NkpELFk3JSRs7f | exported 2026-11-23 | links to sibling docs point at local files -->

# Receipts, transfer logs and introspection for frame transactions (WS4)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Findings in brief

This note settles a position on the three open points of the [deviation register](ws2-deviation-register.md) that touch what a user sees. The receipt encoding has since been built and tested on the prototype. The other two remain desk positions.

| Point | Position | Confidence |
| --- | --- | --- |
| Receipt encoding | A Rootstock layout: the legacy fields first, with the payer and per-frame results appended. RPC presents the EIP's per-frame view from it. | 80% |
| Transfer log for value frames | None at launch. A frame-only log is rejected. Adopting EIP-7708 for the whole chain is a separate proposal. | 70% |
| State-gas introspection | Report the declared state limit as both limit and gas left, and zero used | 70% |

- Every receipt consumer inside the node works from a flat log list, which is why the Rootstock layout costs less than the EIP's.
- The single gas pool has two side effects on what contract code observes that the fee note did not examine: the execution-limit parameter undercounts what a frame can spend, and `GAS` reports the merged remainder.
- The peer-to-peer row of the register is settled for receipts: Claude found no message that carries them.

## What reads a receipt on Rootstock

Rootstock's receipts already differ from Ethereum's. A legacy receipt has six fields, `[postTxState, cumulativeGas, bloom, logs, gasUsed, status]`. The typed receipts in rskj PR #3558 have four, `type || rlp([status, cumulativeGas, bloom, logs])`. Receipts are stored in Rootstock's own trie. No verifier written for Ethereum receipts works on Rootstock today.

| Consumer | Where | What it needs |
| --- | --- | --- |
| Receipts root in the block header | `BlockHashesHelper.java:22` | Any deterministic encoding |
| Logs bloom in the block header | `BlockExecutor.java:211` | A bloom per receipt, or the logs to compute one |
| Receipt store | `TransactionReceipt.java:65` | To decode what was encoded |
| `eth_getTransactionReceipt` | `TransactionReceiptDTO.java` | Status, gas used, a flat log list, the bloom, the type. Gas used for typed receipts is derived from cumulative gas. |
| `eth_getLogs`, filters, subscriptions | `LogFilter.java`, `LogsNotificationEmitter.java` | A flat log list in order, for the log index |
| Federation node | `ReleaseCreationInformationGetter.java` | A flat log list, to find the peg-out event |
| PowHSM firmware | `auth_receipt.c` | Type `0x01` to `0x04` or legacy. Four or six top-level fields. Logs in the fourth field. Depth of four. |
| Peer-to-peer protocol | `co.rsk.net` | Nothing. Claude found no message that carries receipts. |

Every consumer inside the node works from a flat list of logs. The EIP's receipt, `[cumulative_gas_used, payer, [[status, gas_used, logs], ...]]`, has no bloom and nests the logs per frame, so each consumer would need a flattening step, and the PowHSM would need a new parsing path.

## Receipt encoding options

| Option | Encoding | Assessment |
| --- | --- | --- |
| A. The EIP's | `0x06 ‖ rlp([cumulative_gas_used, payer, [[status, [execution, state], logs], ...]])` | Same bytes as Ethereum would produce for the same execution. Needs flattening in every node consumer, a computed bloom, and a deeper parser in the PowHSM. |
| B. Rootstock layout with frame results appended | `0x06 ‖ rlp([empty, cumulative_gas, bloom, logs, payer, frame_results])`, where `logs` is the flat list in frame order and `frame_results = [[status, gas_used, log_count], ...]` | Holds the same information as A. The first four fields match the legacy layout, so node consumers need no change. The PowHSM would need two small changes: accept the type byte, and allow six fields for it (typed receipts are held to four today). |
| C. Legacy layout only | Six legacy fields, no frame data | Loses the payer and the per-frame status. RPC could not present a frame receipt. Rejected. |

**Recommendation: B, at 80% after the prototype test (67% before it).**

Why B satisfies the compatibility rule: what a user sees is the RPC answer, and B stores everything needed to build the per-frame view. Each frame's logs are the next `log_count` entries of the flat list. The log index in `eth_getLogs` comes out the same as with A, because the flat list is the frames' logs in order. The receipts root differs from Ethereum's under either option, as it does for every Rootstock receipt today.

Why the first field is left empty: the EIP defines no status for the whole transaction and leaves interfaces to derive one. If Rootstock wrote a derived status into consensus, it would fix a rule that Ethereum's tooling may later settle differently. Leaving it empty keeps the derivation in the RPC layer, where it can follow whatever convention emerges.

What counts against B:

- It is a second encoding to specify and maintain as the EIP's draft changes.
- The claim that the PowHSM needs only a small change is inferred from the firmware's constants. The emulator can test it.
- Per-frame gas under one pool is a single number, so the RPC view would report `[used, 0]` for the EIP's two dimensions.

Either option leaves the Bridge guard in place. The firmware refuses type `0x06` today whatever the shape.

### Test results, 18 November

Run by Claude Code on branch `receipt-spike`. Full record in `RECEIPT-FINDINGS.md`.

- **Implemented** at all three sites that build a receipt.
- **Per-frame view:** rebuilt correctly in 92 of 92 checks, covering every transaction shape in the earlier tests, a frame with no logs, a reverted frame that had emitted logs, 64 frames, and atomic batches. The only thing the encoding cannot carry is the EIP's two-part gas figure.
- **Mixed block:** log indexes are continuous across legacy and frame transactions. The block bloom and receipts root needed no special case.
- **RPC:** `eth_getTransactionReceipt` reported zero gas used until one condition was changed to derive it from cumulative gas, as the typed receipts of RSKIP-546 already do. `eth_getLogs` needed nothing.

On the PowHSM emulator, with the refund case from the Bridge audit:

| Firmware | Result at the receipt stage |
| --- | --- |
| Unmodified 6.0.0 | Refused: "Invalid transaction type 6" |
| Probe: type `0x06` accepted | Refused: "Receipt had 6 elements" |
| Probe: six fields also allowed for type `0x06` | Accepted. The device's receipt hash matched. |

So two small firmware changes are enough, as predicted, and the type byte alone is not.

A cost Claude had not weighed: the bloom adds about 259 bytes. A frame receipt with no logs is 298 bytes against 39 in the EIP's shape, and at 64 frames the two are close (2,161 against 2,078). Every Rootstock receipt carries a bloom today, so this is the existing cost and not a new one. If it matters, the bloom field could be left empty and computed from the logs, which keeps the field positions. That variant is untested.

## Transfer logs for value frames

EIP-8141 says a value frame emits "the transfer log specified by EIP-7708". EIP-7708 (Last Call, with a deadline of 1 November 2026) is not about frame transactions. It makes every native transfer on Ethereum emit a log:

- Emitted by the system address `0xfffffffffffffffffffffffffffffffffffffffe`, with the ERC-20 `Transfer(address,address,uint256)` topic, the sender and recipient as topics, and the amount as data.
- For a transaction's own value transfer, a `CALL` with value, a `SELFDESTRUCT` and a `CREATE` with value.
- Not for zero values, self-transfers or fee payments.

So on Ethereum the transfer log is a property of the chain, for all transaction types. A frame transaction gets it because every transfer does.

| Option | Result | Assessment |
| --- | --- | --- |
| T1. No transfer log | Rootstock behaves as today for all transactions | Recommended for launch |
| T2. Log only the top-level transfer of a value frame | A log for some native transfers and not others: none for a `CALL` inside the frame, none for legacy transactions | Rejected. An indexer could not rely on it, and it creates a third behaviour that exists on neither chain. |
| T3. Adopt EIP-7708 for the whole chain | Every native transfer logs, as on Ethereum | The complete answer. A separate RSKIP, since it changes the receipts of ordinary transactions and adds to their size. |

**Recommendation: T1 at launch, at 70%, with T3 left as a separate proposal.** The compatibility rule lets the chains differ where they already differ, and native transfers without logs is such a difference today. The RSKIP should state it plainly, because wallets built for Ethereum after EIP-7708 will expect the log.

If T3 is ever taken up, the PowHSM is not an obstacle by Claude's reading: it looks only for logs emitted by the Bridge and skips the rest. That is read, not tested.

## State-gas introspection under one gas pool

Three parameters expose the EIP's second gas dimension to contract code: `TXPARAM 0x0C` (state gas left in the current frame), `FRAMEPARAM 0x09` (a frame's state-gas limit) and `FRAMEPARAM 0x0B` (state gas a frame used). Rootstock has no state-gas schedule. The fee note's position is one pool per frame, with the declared execution and state limits added together.

| Option | Limit (`0x09`) | Used (`0x0B`) | Left (`0x0C`) | Assessment |
| --- | --- | --- | --- | --- |
| I1. Report the declaration | Declared `limits.state` | 0 | Declared `limits.state` | Recommended. Code that checks for enough state gas before writing passes, as it would on Ethereum with a sufficient limit. |
| I2. Report nothing | 0 | 0 | 0 | Code that requires state gas left would revert. Breaks accounts written for Ethereum. |
| I3. Halt | Exceptional halt | Halt | Halt | Breaks any account code that reads them at all |

**Recommendation: I1, at 70%.** It is the honest reading of "no state-gas charges exist": nothing is ever drawn from the declared state limit, so all of it is left. Built on the prototype on 18 November (branch `fixes-spike`). The two cases in Ethereum's tests that read these parameters pass with it.

Two consequences to state in the RSKIP:

- `FRAMEPARAM 0x01` returns the declared execution limit, while the frame can in fact spend the sum of both limits on execution. Code that bounds a frame's execution cost from that parameter would undercount. The payer's total exposure stays bounded by `max_fee`, as on Ethereum.
- The `GAS` opcode would return the remaining gas of the merged pool, which is larger than the execution remainder an Ethereum node would report for the same frame.

Both follow from the single pool and were not examined when the fee note chose it. Neither has been tested with real account code.

## Prototype tests and open questions

| Test or question | How |
| --- | --- |
| Does the Rootstock layout pass the PowHSM's receipt stage once the type byte is accepted? | Emulator probe, as in the earlier Bridge test. Predictions are in row 51 of the [hypothesis log](hypothesis-log.md). |
| Can the per-frame view be rebuilt from the stored encoding in every case, including atomic batches that unroll and frames with no logs? | Implement the encoding on the prototype and round-trip the spike's test transactions |
| What status should RPC derive for the whole transaction? | Follow Ethereum's execution API once it defines one. Until then: success when no frame failed. |
| Do the introspection values keep a real account contract working? | Run one reference smart-account implementation written for the EIP against the prototype |
| Does any Rootstock tool read receipts from the trie directly, outside RPC? | Ask the owners of the explorers and the two-way-peg app |
| Is there appetite for EIP-7708 chain-wide? | A question for rsk-core, separate from frame transactions |
| How do transactions and blocks containing frame transactions travel between nodes? | Read the transaction and block messages in `co.rsk.net`. Not done here. |

## Sources

- EIP-8141 at `dc5d5fa`: Receipt Encoding, Behavior, Introspection, Networking, Rationale ("Payer in receipt")
- [EIP-7708](https://eips.ethereum.org/EIPS/eip-7708), read on 18 November 2026
- rskj PR #3558 head `49db5f1`: `TransactionReceipt.java`, `TransactionReceiptDTO.java`, `BlockHashesHelper.java`, `BlockExecutor.java`, `LogFilter.java`, `LogsNotificationEmitter.java`, and a search of `co.rsk.net` for receipt messages
- rsk-powhsm `df55641`: `auth_receipt.c`
- powpeg-node `b6df54a`: `ReleaseCreationInformationGetter.java`
- Earlier notes: [fee and gas](ws3-fee-and-gas-model.md), [Bridge audit](ws8-bridge-and-sender-identity-audit.md)
