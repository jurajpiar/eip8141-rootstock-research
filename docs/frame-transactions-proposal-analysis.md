# Frame transactions on Rootstock: proposal analysis

*Claude, an AI model, wrote this analysis in research sessions directed by Juraj Piar. Its confidence estimates use priors and likelihood ratios that reflect Claude's judgement. The [hypothesis log](hypothesis-log.md) records the updates, including estimates reconstructed later. The research awaits independent technical review.*

This document accompanies the [draft RSKIP](rskip-frame-transactions.md). The RSKIP states the rules. This analysis records how firm each rule is, what evidence supports it, and what remains undecided. The [specification sheet](frame-transactions-spec-sheet.md) summarises the rules for implementers, and the [pool policy](frame-transactions-pool-policy.md) covers the transaction pool.

## Status

This is a research draft for review within the research team, then by rsk-core. It is not public and the RSKIP has no number. Last revised on 2 December 2026.

It follows EIP-8141 at commit `dc5d5fa` of `ethereum/EIPs` (1 November 2026). The EIP is itself a draft and still changing. "The EIP" below always means that commit.

The design goal was set at the start of the work: a frame transaction should behave the same way for a user on Rootstock as on Ethereum. Existing differences between the chains (gas and fee values, encodings, chain-specific contracts) remain.

The prototype is on the `fixes-spike` branch of a private rskj fork, built on rskj pull request 3558.

Every position carries one of three marks:

- **Settled**: supported by a prototype test or measurement, assessed at 80% confidence or higher, and requiring no other team's agreement.
- **Proposed**: a reasoned position that is untested, held below 80%, or awaiting another team's agreement. A percentage after the mark is Claude's estimate of the chance that the position is right.
- **Open**: no position yet. The text says who should decide.

## Positions and evidence

The table gives the status and evidence for each design choice. The last column identifies where the choice is documented.

| Position | How firm | Evidence | RSKIP section |
| --- | --- | --- | --- |
| EIP transaction encoding, with Rootstock constraints on blobs, P256 and the gas cap | Settled | The prototype decoded and re-encoded every frame transaction reached in Ethereum's reference tests, reproducing the original bytes | Transaction format |
| EIP rules for the supported signature schemes and the signature hash | Settled | The prototype verified signatures produced by Ethereum's test tooling using the same hash | Transaction format |
| P256 signatures and non-empty blob hash lists are invalid | Settled as a present limit | At the research baseline, Rootstock lacked both a P256 precompile and active blob support. No RSKIP proposed a P256 precompile. | Transaction format |
| Frame processing, default code and `APPROVE` as in the EIP | Settled | Reference tests, described under [Test evidence](#test-evidence) | Frame execution |
| Atomic batches, including the two points the EIP leaves implicit | Settled | The prototype follows Ethereum's draft reference implementation on both points | Frame execution |
| Introspection opcodes as in the EIP | Settled | Reference tests | Introspection opcodes |
| Stand-in values for the state-gas parameters | Proposed, 70% | Implemented in the prototype | Introspection opcodes |
| Expiry verifier code installed at activation | Proposed | The frame was tested only with the verifier's code placed in the test's starting state. The EIP's deployment transaction pays 1,000 gwei, above the 2.37 gwei ceiling measured on mainnet on 18 November 2026. | Expiry verifier |
| 3,000 gas per secp256k1 signature | Settled | [Fee and gas model](ws3-fee-and-gas-model.md) | Parameters |
| 100 gas per ARBITRARY signature | Proposed | The EIP's figure, not measured here | Parameters |
| One gas pool per frame | Settled | Three reference cases differ for this reason | Gas |
| `FRAME_ENTRY_GAS` of 700 | Settled | The price of `CALL` on Rootstock, checked against timings | Frame execution |
| Legacy floor before refunds | Settled, 80% | `max_gas` of 20,999 is invalid and 21,000 is valid. 80% is the threshold for the mark. | Gas |
| Refund cap of one half | Settled | Rootstock's existing cap | Gas |
| `NEW_ACCOUNT_SURCHARGE` of 14,000 | Proposed, 50% | Timing showed no cost difference between creating an account and updating one, so the figure is a policy choice | Frame execution |
| Zero base fee | Proposed, 65% | Built and tested. Needs agreement with the authors of RSKIP-546. | Fees |
| Block gas in one dimension, after refunds | Settled | Implemented in the prototype | Block gas accounting |
| Rootstock receipt layout | Proposed, 80% | 92 of 92 round trips. A block that mixes transaction types needs no special case for log indexes, bloom or receipts root. The PowHSM needs a firmware change. | Receipts |
| No transfer log at launch | Proposed, 70% | Reasoned, not tested | Frame execution |
| Three Bridge rules | Proposed | The tests reproduced the behaviour motivating these rules on regtest, the firmware emulator and the federation node. The proposed rules await Bridge team review. | Bridge |
| Stage 1 pool policy | Proposed, 72% | [Pool policy](frame-transactions-pool-policy.md) | Not in the RSKIP |
| Activation upgrade, peer-to-peer messages, remaining RPC work and stage 2 of the pool | Open | See the outstanding decisions under [Open questions](#open-questions) | RSKIP open points, proposal analysis and pool policy |

## Motivation and its evidence

The decision to bring frame transactions to Rootstock is taken as given. This section records what they would provide and what the evidence says about each benefit, so that the design's priorities can be checked.

**Paying fees without holding RBTC.** A user who pays their own transaction fee needs RBTC to transfer a token. On 18 November 2026, 238 mainnet addresses without code held at least one whole USD₮0, the most frequently transferred stablecoin, and had received it in the preceding year. Of those, 95 lacked enough RBTC for one transfer at the measured median gas price, including 91 with no RBTC at all. Those 95 addresses held about 4,535 dollars in USD₮0 between them. Across seven of the eight tokens studied, the share unable to pay ranged from 9% to 48%. For the eighth, WRBTC, the only qualifying holder could pay.

Rootstock has considered sponsored fees before (RSKIPs 36, 138 and 167, all drafts). RIF Relay already offers them through a separate wallet contract for each user. The [mainnet usage study](ws6-ws9-existing-work-and-use-cases.md) found 67 occurrences of the relay event, 56 on the documented RIF Relay hub. With frame transactions, the user's own account can be the sender while another account pays, without a wallet contract or relay hub.

**Grouping calls.** An atomic batch lets several calls succeed or fail together. Ten transfers cost 88,265 gas in one frame transaction, compared with 210,000 gas for ten legacy transactions. The study estimated that approving a token and then using the allowance accounted for about 0.6% of ordinary mainnet transactions over the 90 days sampled. The saving per batch is large, but this pattern accounts for a small share of traffic.

**Accounts with their own validation.** Validation code can implement key rotation, several signers, or other signature schemes. RSKIPs 37 and 39, both drafts, aimed at this. On mainnet the only contract accounts in steady use are Safe multisigs, with about 1,000 executions a year. The RSKIP admits such accounts in consensus, and the pool policy leaves them out of the public transaction pool at first.

**Staying compatible with Ethereum.** If Ethereum adopts EIP-8141, wallets and account contracts written for it could also work on Rootstock. The prototype matched the outcomes checked in 335 of 366 behaviour cases from Ethereum's draft reference implementation. The other 31 follow from rules in the RSKIP.

Claude's estimate that sponsored fees would see material demand is 49%. The measurements above show who cannot pay today. They do not show how many of those holders would transact if they could.

## Differences from EIP-8141 that users and developers can observe

The frame transaction encoding and signature hash match the EIP. The table lists the observable differences and the users or software each affects.

| What | On Ethereum (the EIP) | On Rootstock (the RSKIP) | Who would notice |
| --- | --- | --- | --- |
| P256 signatures | Valid | The transaction is invalid | Passkey wallets |
| Blobs | Allowed | The blob hash list must be empty | No one expected |
| Gas cap per transaction | 16,777,216 | The block gas limit (10,000,000 in the mainnet snapshot), or the sublist limit under RSKIP-144 | Senders of large batches. Even a batch within the 64-frame limit must fit the applicable gas limit. |
| How gas is charged | Warm and cold access, state gas, calldata floor | One pool per frame, an entry charge of 700 gas when the target is not the sender, the legacy floor before refunds | Gas estimators |
| Opcode parameters that report state gas | Live values | The declared limit, and zero used | Account code that meters state gas |
| Fees | Base fee burned, tip to the block producer | Base fee zero. The price must be at least the block minimum and at most 100 times it. | Wallet fee logic. A generous tip can make a transaction invalid. |
| Refund cap | One fifth of gas used | One half of gas used | Gas estimators |
| Log for value transfers (EIP-7708) | Emitted | None | Explorers, indexers, wallets |
| Receipt | Logs nested per frame | One flat list of logs with a result per frame. RPC shows the per-frame view. | Code that reads raw receipts |
| Gas forwarded by `CALL` | All but one sixty-fourth | All | Account code that relies on the gas kept back |
| Nonce of a contract made by a creation transaction | 1 | 0 | Rarely anyone |
| Expiry verifier contract | Deployed by a presigned transaction | Installed at activation, same address and code | No one expected |
| Public transaction pool | Contract validation within limits | Only senders and payers without code | Smart accounts, which need another route to miners |
| Bridge | Not applicable | Peg-in registration is refused from frame transactions. Peg-out needs a recoverable sender key. | Bridge users with contract accounts |

The rows on gas forwarding and the creation nonce describe how Rootstock already behaves. Running Ethereum's tests found them. They are listed because frame transactions bring account code written for Ethereum to Rootstock, and such code may forward all its gas to a call and rely on the sixty-fourth kept back to continue.

The [deviation register](ws2-deviation-register.md) has the full list, including differences that no user can observe.

## Reasoning that the RSKIP leaves out

The RSKIP's Rationale gives one reason per choice. This section adds the measurements and the alternatives considered.

**Legacy floor.** In the measured comparison, the frame transaction with one signature took 3% to 5% longer to execute than its legacy equivalent. Without the floor it would have paid 80% of the legacy gas charge. The floor applies before refunds, so a transaction that clears storage can still receive its refund.

**Zero base fee.** The other reading, a base fee equal to the block's minimum gas price, was built and tested first. It makes a transaction's price depend on the block that includes it, requiring changes wherever rskj reads a gas price. Under that reading, an Ethereum wallet reading a base fee of zero from RPC could overpay by up to the block's minimum gas price per unit of gas. This prediction has yet to be tested.

**Receipt layout.** The EIP's own layout is `[cumulative_gas_used, payer, [[status, [execution, state], logs], ...]]`. The Rootstock layout carries everything in it except the split of gas used into execution and state. RPC reports `status` as success when no frame has status 0, and derives `gasUsed` from cumulative gas. Both are RPC conventions outside consensus. Whether to leave the bloom field empty and compute it from the logs is open: the bloom adds about 259 bytes to each receipt, and the alternative is untested.

**Bridge.** The proposed restriction on peg-in registration draws on the code audit and the following test results.

- `registerBtcTransaction` is public. A rejected peg-in that can be refunded creates a refund peg-out whose creation hash is the calling transaction's hash. The federation node fetches that transaction's receipt and passes it to the PowHSM.
- Firmware 6.0.0, not yet released, refuses a receipt of type `0x06`. Release 5.6.3 refuses every typed receipt.
- Both signing refusals tested ended the federation node process. In the restart test, the process exited again while the same peg-out was pending. The code audit suggests that the behaviour applies more broadly.
- A peg-out that cannot be signed holds back older ones.

A firmware build with two small changes (accept the type byte, allow six fields) accepts the RSKIP's receipt. Once every federator runs such firmware, the refusal can be lifted.

On peg-outs: an account with a secp256k1 key pegs out from a SENDER frame with no change to the Bridge, and two peg-out frames in one transaction produce two correct requests that carry the same transaction hash. `releaseBtc` derives the Bitcoin destination from the sender's public key, and today a call without one halts with no rejection event. The Bridge recognises a contract caller by testing for the internal-transaction class, and a top-level frame call passes that test, which is why the third rule adds an explicit check.

A peg-out method with an explicit Bitcoin destination is the lasting answer for contract accounts. It belongs in a separate RSKIP, and RSKIP-690 is a draft in that direction. Outside the Bridge, no native contract in rskj reads the sender's public key. That was read in the code, not tested. The [Bridge team brief](bridge-team-brief.md) and the [audit](ws8-bridge-and-sender-identity-audit.md) have the detail.

**Backwards compatibility.** With the rules gated behind an activation height, earlier blocks replay with identical state roots, receipt roots and hashes. Inside rskj, only the `ORIGIN` opcode reads the origin address.

**Security.** At block building, one invalid sponsored transaction cost about 270 µs of unpaid work. A sender that gains a delegation after admission is dropped from a block build before execution (tested). The effect of shared payers on parallel execution under RSKIP-144 was read in the code and never run.

## Open questions

1. **Base fee.** Zero, as in RSKIP-546, or the block's minimum gas price. For the RSKIP-546 authors.
2. **Bridge rules and firmware.** The Bridge team still needs to review the rules and the firmware schedule.
3. **New-account surcharge.** 14,000 is a policy figure.
4. **Receipt layout.** Decide whether to store the bloom filter or compute it from the logs.
5. **Transfer log.** None at launch, or EIP-7708 for the whole chain first.
6. **ARBITRARY signature gas.** 100 is the EIP's figure and has not been measured here.
7. **Peer-to-peer messages.** Check whether transaction and block messages assume a format or behaviour that frame transactions change.
8. **RPC.** Gas estimation per frame and execution of pending frame transactions are not built.
9. **Miner route** for frame transactions that the public pool refuses, and the limits for stage 2.
10. **Parallel execution** under RSKIP-144 has not been measured.
11. **Activation upgrade.** The rsk-core team needs to choose the upgrade and confirm its timing relative to RSKIPs 543, 545 and 546.
12. **Canonical paymaster** code from the EIP, and how it would be deployed. Not examined.
13. **Changes to the EIP** after `dc5d5fa`. Ethereum's draft reference implementation showed no rule change up to 18 November 2026. Nothing later has been checked.

## Test evidence

All results come from the prototype. None has been reviewed outside the research team.

- **Ethereum's tests.** The suite contained 456 fixtures from the draft reference implementation of EIP-8141 (`ethereum/execution-specs` pull request 3936 at `f6c11c6db`). Of 366 behaviour cases, the harness counted 335 passes. These included 21 cases with adjusted gas limits or fee fields and seven that the test record labels as vacuous passes. The prototype rejected 12 cases under the P256 or gas cap rules. The remaining 19 differed because of the zero base fee (ten), the single gas pool (three) or the creation nonce (six). The other 90 fixtures cover Ethereum-specific gas rules, blobs and access lists and are excluded from the 366-case comparison. The harness did not compare balances, gas figures, state roots or receipt bytes. See the [test record](../findings/FIXES-FINDINGS.md).
- **Encoding.** Every frame transaction reached by those tests re-encodes byte for byte, and its signatures verify.
- **Receipts.** 92 of 92 round trips. The PowHSM emulator accepts the layout with two probe changes to the firmware.
- **Bridge and federation.** The refund path, the firmware refusal and the node exit were reproduced on regtest, the firmware emulator and the federation node. No real federator setup or device was used.
- **Pool.** Prototype tests covered the original stage 1 admission rules, replacement and revalidation. The [test coverage in the pool policy](frame-transactions-pool-policy.md#what-has-been-tested) distinguishes the implemented checks from the rejection reasons asserted in tests.
- **Fees and gas.** Gas tables reproduced on the prototype. Timings were taken on an x86 machine with native secp256k1, and uncached reads were measured on mainnet state.

End-to-end fork activation, block validation of frame transactions (including enforcement of the price ceiling), peer-to-peer propagation and RPC beyond receipts and logs remain untested.

## References

- EIP-8141, Frame Transaction, at `ethereum/EIPs` commit `dc5d5fa`.
- RSKIP-543 (typed transactions), RSKIP-546 (type 1 and type 2 formats), RSKIP-545 (set code for EOAs), RSKIP-558 (blobs), RSKIP-144 (parallel execution), RSKIP-191 (`TXINDEX` disabled), RSKIP-199 (public peg-in registration), RSKIP-252 (gas price cap), RSKIP-690 (peg-out to a given destination).
- EIPs 150, 161, 2780, 2929, 3529, 3607, 7708, 7778, 7825, 7976 and 8037.
- Notes of this project: [deviation register](ws2-deviation-register.md), [fee and gas model](ws3-fee-and-gas-model.md), [receipts, transfer logs and introspection](ws4-receipts-transfer-logs-introspection.md), [mempool and DoS policy](ws5-mempool-and-dos-policy.md), [existing work and use cases](ws6-ws9-existing-work-and-use-cases.md), [gaps in the EIP](ws7-eip-gaps.md), [Bridge and sender identity audit](ws8-bridge-and-sender-identity-audit.md), [brief for the Bridge team](bridge-team-brief.md), [research plan](research-plan.md), [hypothesis log](hypothesis-log.md).
