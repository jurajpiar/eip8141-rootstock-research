<!-- Source: https://claude.ai/artifact/1fNvU1WxbsDSTXDJrbFG7n | exported 2026-11-23 | links to sibling docs point at local files -->

# Research plan: Frame Transactions (EIP-8141) on Rootstock

Nov 16, 2026 · @Shan Claudon

## Goal and research questions

The output is a design for frame transactions on Rootstock: a draft RSKIP and a working rskj prototype. The decision to build them is taken as given. Five questions drive the work.

1. **Cost.** Which rskj subsystems change, and how much of that work is already scheduled through Cardamom?
2. **Feasibility gap.** Which parts of EIP-8141 port unchanged, which need adaptation, and which cannot work on Rootstock at all?
3. **Improvement.** Where does Rootstock's design (merge mining, no EIP-1559, no FOCIL or VOPS, the Bridge) allow a simpler or stronger variant than Ethereum's?
4. **Spec gaps.** Which open problems in the draft EIP does Rootstock inherit, and which can it sidestep or fix?
5. **Existing work.** Do any RSKIPs or other proposals on Rootstock exist that intersect with EIP-8141?

Each question is answered when it has a written finding with evidence (spec text, rskj code reference, or a prototype test) and a stated confidence level.

## Status on 17 November 2026

Verification, the code spike and the fee model are done. Mempool policy is now the largest open risk and comes next. The work ran out of the planned order, because the spike and the fee measurements produced evidence faster than desk research would have.

| # | Workstream | Status | What is left |
| --- | --- | --- | --- |
| WS1 | Dependency gap | Not started | Rebuild the tree and compare with frame-tx-helper |
| WS2 | Spec walk-through | Every rule read against Rootstock: [deviation register](ws2-deviation-register.md), 45 rows, five new deviations | Four rows with no position (expiry verifier, transfer log, receipt, peer-to-peer messages). Ten items unread or untested, listed in the register. |
| WS3 | Fee and gas model | Drafted and measured: [fee and gas note](ws3-fee-and-gas-model.md) | The base fee reading, to agree with the RSKIP-546 authors. A paired check of the floor. |
| WS4 | Execution and consensus | Spike covers opcode gating, payer split and receipt sites. Desk positions on receipt encoding, transfer logs and introspection: [receipts note](ws4-receipts-transfer-logs-introspection.md) | Receipt encoding, atomic batches and transient storage are built and tested. Left: the RPC presentation, parallel execution, and six ambiguities in the EIP's batch rules to raise upstream. |
| WS5 | Mempool and DoS | Stage 1 implemented and tested on the spike: [mempool and DoS note](ws5-mempool-and-dos-policy.md) | Measure the limits for stage 2. Ask rsk-core how miners take transactions directly. Decide on a stage 1b for the canonical paymaster. |
| WS6 | Use cases and alternatives | Desk research done: [existing work and use cases note](ws6-ws9-existing-work-and-use-cases.md). Stage 1 is enough to launch at about 70%. | Usage figures for RIF Relay and ERC-4337 on Rootstock. Wallet teams' need for contract senders. |
| WS7 | Spec gap review | Seven gaps in the EIP's text written up, internal only: [EIP gaps note](ws7-eip-gaps.md). The EIP is unchanged since the pin. | Read the rest of the discussion thread and the open pull requests. A decision on whether to raise anything upstream. |
| WS8 | Bridge and sender identity | Code audit done: [Bridge and sender identity note](ws8-bridge-and-sender-identity-audit.md). Main finding confirmed by test: a frame receipt is rejected by the PowHSM and the stuck peg-out holds back older ones. | Bridge team review of the three launch changes, which are now a precondition for activation. A separate RSKIP for peg-outs with an explicit BTC destination. |
| WS9 | Existing Rootstock work | Survey done, same note. 21 rows of intersecting RSKIPs, RIF Relay mapped onto frames. | Why RSKIP-29 was rejected and RSKIP-239 deferred. |

**What the fee work changed for the rest of the plan**

- **WS5 has a concrete starting constraint.** On mainnet state an uncached account read took 7 to 15 milliseconds in the worst case. In a block that work is paid for. In the pool a `VERIFY` frame that fails is not. The pool's sender-balance check would also reject sponsored senders as it stands.
- **A new dependency on RSKIP-546.** Whether the base fee is zero or the block's minimum gas price must be read the same way for all typed transactions. That needs its authors and gates the fee section of the RSKIP.
- **A second deliverable.** Three findings concern Rootstock's gas schedule as a whole and are outside this RSKIP: uncached reads and large-code loading are under-priced by existing opcodes, and the Bridge's peg-out path recovers a key twice. They go to rsk-core as a separate note.
- **A rule for measurements.** Time converts to gas differently under every reference, by a factor of up to 75. Constants are judged by like-for-like comparison: frame entry against `CALL`, frame signatures against `ecrecover`, a frame transaction against a legacy one. Timings are trusted only after the prototype path has been profiled, since one defect in the spike distorted several results until it was found.

## Baseline: EIP-8141 as of today

EIP-8141 is still a Draft, and press reports say it moved to Scheduled for Inclusion in Hegotá on 27 August 2026, with mainnet expected in 2027. No primary source for that date has been checked. Constants and mempool rules are still changing, so every finding must cite a pinned spec commit.

| Area | Current draft |
| --- | --- |
| Envelope | Type `0x06`. Payload: `chain_id, nonce, sender, frames, signatures, fees, blob_versioned_hashes`. Up to 64 frames. |
| Frame | `[mode, flags, target, limits, value, data]`, with separate execution and state gas limits. |
| Modes | `DEFAULT` (caller is `ENTRY_POINT`), `VERIFY` (static, must call `APPROVE`), `SENDER` (caller is `tx.sender`, may carry value). |
| Opcodes | `APPROVE` 0xaa, `TXPARAM` 0xb0, `FRAMEDATALOAD` 0xb1, `FRAMEDATACOPY` 0xb2, `FRAMEPARAM` 0xb3, `SIGPARAM` 0xb4, `SIGDATACOPY` 0xb5. |
| Signatures | Protocol-validated list: `ARBITRARY`, `SECP256K1`, `P256`. Codeless EOAs get default verification code. |
| Fees | The field `max_fee` is a total budget in wei, alongside a per-gas priority fee. Payer is whichever target approves payment. Nonce increments inside `APPROVE`. |
| Receipt | Per-frame status, gas and logs. No transaction-level status. |
| Requires | EIPs 1559, 2718, 2780, 3529, 3607, 4844, 7594, 7702, 7708, 7778, 7825, 7976, 8037. |
| Mempool | Restrictive tier in the EIP (100k validation gas cap, storage reads limited to sender, banned opcodes). Expansive tier in draft ERC-8421. |

The [mempool strategy page](https://eip8141.io/mempool-strategy) lists ten open problems. The ones most relevant here are the contested 100k verification cap, the stalled canonical paymaster, one pending transaction per sender, and inconsistent receipts and RPC across devnet clients.

## Rootstock differences that matter

Several of the thirteen required EIPs (1559 and 4844 at least) have no Rootstock equivalent today, and the fee and mempool sections assume Ethereum infrastructure that Rootstock lacks. Rows marked verified were checked against rskj master at commit 36e3780 (16 November 2026).

| Difference | Effect on EIP-8141 | Evidence |
| --- | --- | --- |
| Bridge reads the `Transaction` object | Authorisation uses `rskTx.getSender()`. The BTC peg-out address comes from `tx.getKey()`, the recovered ECDSA key. Calls from `InternalTransaction` are rejected. A frame transaction may carry no secp256k1 key, and value is per frame. The Bridge very likely needs a change. | Verified: `BridgeUtils.java:455`, `:498`. Other `getSender` sites reported by reviewers. |
| Typed transactions and EIP-7702 are proposed for Cardamom (RSKIP-543, 545, 546), all Draft | The prototype needs these as its base. Cardamom has no mainnet height yet (cardamom1000 = -1 in main.conf). Type byte `0x06` is undefined in RSKIP-543's standard typed range, so it is free (PR #708). Rootstock-only types sit under a 0x02 prefix. | [RSKIP-694](https://research.rsk.dev/t/rskip-694-network-upgrade-cardamom/552) |
| No EIP-1559 fee market. Type 2 uses `min(maxFee, maxPriorityFee)` as gas price. | `max_fee`, base fee checks, burn and `GASPRICE` need redefinition. `BASEFEE` already returns the minimum gas price (RSKIP-412), a candidate anchor for `max_fee`. | [RSKIP-546](https://ips.rootstock.io/IPs/RSKIP546.html). `BASEFEE` verified at line 1098 of `VM.java`. |
| Minimum gas price set by miners per block | Admission and sponsor balance checks are unclear when the payer is only known at `APPROVE`. | Open |
| REMASC fee distribution, upfront charge | Fees are credited to the REMASC address at finalisation. rskj debits the sender for `gasPrice * gasLimit` before execution, while frames charge at `APPROVE`. How deep the executor change goes is open. | Verified: `TransactionExecutor.java` line 606. |
| Parallel execution (RSKIP-144) is testnet-only | The miner assigns sublists from the keys each transaction reads and writes, so a late payer is one more written key. A busy sponsor serialises its transactions. The sublist gas limit caps a single transaction. | Verified: `reed810 = -1` in `main.conf`. Mechanism verified in `ParallelizeTransactionHandler`. |
| `0xaa` was `TXINDEX` | RSKIP-191 disabled it at Iris (mainnet block 3,614,800), so `APPROVE` can take `0xaa` behind an activation height. Check deployed bytecode that contains `0xaa` and historical replay. `0xb0` to `0xb5` are free. | Verified: `VM.java:1968`, `main.conf` |
| Per-frame receipts, no transaction status | RPC clients and indexers break. PowHSM firmware parses the receipt of the peg-out creation transaction to a fixed RLP depth of 4. Frame receipts nest logs deeper, so the HSM would reject one. Peg-outs are created only in updateCollections, which is limited to federation members (Bridge.java:1598), so this applies only if a federator sends a frame transaction. | Verified: auth\_receipt.c in rsk-powhsm, ReleaseCreationInformationGetter in powpeg-node |
| Access lists are charged but ignored. No warm/cold pricing. | Access costs are flat, so the access journal and `ORIGIN` warm/cold rules reduce to nothing. | RSKIP-546. Warm/cold is a working assumption in [frame-tx-helper](https://github.com/smishraIOV/frame-tx-helper). |
| No blobs (EIP-4844, 7594) | `blob_versioned_hashes` is dead weight. Keep it empty for encoding compatibility or drop it. | Working assumption in frame-tx-helper |
| No FOCIL, VOPS or proposer-builder separation | Much of the restrictive tier's motivation disappears. DoS stays, and now includes block-template cost for merge miners. | Inference |
| Block gas limit is 10,000,000 | `TX_MAX_GAS_LIMIT` of 16,777,216 exceeds a block. Validation gas caps need rescaling. | `reference.conf` line 538 still says 6,800,000 and is stale. Live value 0x989680 from public-node.rsk.co, 16 November 2026. |

## Workstreams

Nine workstreams cover the five research questions. WS1 starts from the dependency mapping in [frame-tx-helper](https://github.com/smishraIOV/frame-tx-helper). That repo is treated as informative and unverified, so its findings are checked before reuse.

| # | Workstream | Method | Output |
| --- | --- | --- | --- |
| WS1 | Dependency gap | Rebuild the transitive dependency tree from the pinned spec and compare it with the 33-EIP tree in frame-tx-helper. Classify each as hard, soft or irrelevant for Rootstock, with rskj code references. | Dependency matrix |
| WS2 | Spec walk-through | Read the pinned spec section by section. Tag every rule as ports unchanged, adapt, or cannot apply. Log each behavioural deviation a user would notice. | Annotated spec diff and deviation register |
| WS3 | Fee and gas model | Redefine `fees`, payer charging at `APPROVE`, refunds and state gas without EIP-1559 or EIP-8037. Cover minimum gas price and the REMASC flow. | Fee design note |
| WS4 | Execution and consensus | Opcode activation, `ORIGIN` and caller semantics, parallel execution, receipts and trie encoding. | rskj impact map by package |
| WS5 | Mempool and DoS | Derive validation rules from Rootstock's threat model (merge mining, block-template cost). Decide caps empirically on the prototype. | Mempool policy draft |
| WS6 | Use cases and alternatives | Rank the Rootstock use cases (gas in tokens, sponsored onboarding, batching) and map how RIF Relay, RSKIP-545 and ERC-4337 users migrate or coexist. | Design priorities and migration notes |
| WS7 | Spec gap review | Track open EIP PRs and the ten open problems. For each, decide whether Rootstock inherits it, avoids it or can fix it. | Gap list, with candidate upstream feedback |
| WS8 | Bridge and sender identity | Audit every place rskj treats the sender as the key recovered from the signature: Bridge, other native contracts, `SignatureCache`, pool validators, RPC. List receipt consumers in the federation stack. | Sender-identity audit and Bridge change options |
| WS9 | Existing Rootstock work | Survey RSKIPs and proposals that intersect with EIP-8141: REMASC, RSKIP-144 and 351, RSKIP-191, RSKIP-412, RSKIP-543, 545 and 546, the earlier RSKIP-167, RIF Relay, native intents and frame-tx-helper. | Intersection map: reuse, conflict or supersede |

## Prototype

The prototype is an rskj fork running on regtest, based on the typed-transaction work for RSKIP-543, 545 and 546 ([rskj PR #3558](https://github.com/rsksmart/rskj/pull/3558)). Its purpose is to test the findings from WS3 to WS5, so it stays minimal.

**In scope**

- Type `0x06` decoding, signature hash and the three frame modes
- `APPROVE` and the six introspection opcodes
- Default code for codeless EOAs with secp256k1
- Per-frame receipts and the RPC changes needed to read them
- A basic validation-prefix check in the transaction pool

**Out of scope for the first pass**

- Blobs, P256 signatures, the expansive mempool tier, and canonical paymaster bytecode

**Tests**

- The sponsored approve-and-swap flow from eip8141.io (sender `VERIFY`, sponsor `VERIFY`, two `SENDER` frames, sponsor post-op)
- Bridge peg-out (expected to fail until the Bridge handles frame senders) requested from a `SENDER` frame
- Adversarial validation frames to measure node cost per rejected transaction
- Cross-check of behaviour against the [ethrex demo](https://demo.eip-8141.ethrex.xyz/) where the rules are unchanged

## Hypotheses and decisions

Each row gives the prior held before reading rskj, the evidence gathered since, and the posterior from Bayes' rule in odds form (posterior odds = prior odds × likelihood ratio). The likelihood ratios are judgements. A ratio of 1 means no diagnostic evidence yet.

| Hypothesis | Prior | Evidence so far | LR | Posterior | Next test |
| --- | --- | --- | --- | --- | --- |
| The fee section needs a Rootstock-specific rewrite | 90% | Done in WS3. The EIP's formulas are kept, and the base fee, the constants and the gas dimensions are replaced. Tested on a branch. | 20 | 99% | A plan to adopt EIP-1559 on Rootstock |
| Per-frame receipts break a federation or HSM consumer | 50% | PowHSM firmware accepts typed receipts only for types `0x01` to `0x04`, with logs in the fourth field. Refunds of rejected peg-ins are created inside `registerBtcTransaction`, which anyone can call, and the node passes the caller's receipt to the PowHSM. A frame transaction there yields a peg-out that cannot be signed. Confirmed on 18 November on the prototype and the firmware emulator. The stuck peg-out also holds back older ones, and each signing attempt ends the federation node's process, again after a restart (both tested). | 34 | 97% | Prototype test against the PowHSM emulator. Bridge team review of the blocking behaviour. |
| Blobs can be left out without loss | 90% | None gathered. Capped at 80% as an inferred claim. | 0.44 | 80% | Activation of EIP-4844 via RSKIP-558 |
| Sponsored transactions lose parallelism under RSKIP-144, if it reaches mainnet | 50% | A transaction that writes a key already written joins that sublist, or the sequential one on conflict (verified). Every sponsored transaction writes the sponsor's balance. | 8 | 89% | Measure on the prototype |
| Bridge code must change to accept frame senders | 35% | Spike Q1: a secp256k1 sender pegs out with no edits under the Bridge package. Keyless senders halt with no reject event. WS8 audit: the cheapest guard against unsignable refund peg-outs is for the Bridge to refuse two methods from frame transactions. | 12 | 85% | Bridge team review of the launch set in the WS8 note: refuse two methods from frame transactions, clean rejection of keyless peg-outs, explicit test for senders with code |
| `0xaa` can be reused for `APPROVE` behind an activation height | 30% | `TXINDEX` throws invalid opcode since Iris. Spike Q5: gating works and pre-activation blocks replay with identical state roots, receipt roots and hashes. | 28 | 92% | Scan deployed bytecode for `0xaa` |
| Two-dimensional gas (EIP-8037) can collapse to one limit per frame | 60% | Tested: one pool per frame, with both limits accepted and added together. | 8 | 92% | WS3 fee design |
| Rootstock can run a looser public mempool policy than Ethereum's restrictive tier | 65% | Against: an uncached account read took 7 to 15 ms on mainnet state, and a failed `VERIFY` frame is never paid for. The tested stage 1 policy had to be stricter than the EIP in four places. | 0.0875 | 14% | WS5 design, then DoS measurements on the consolidated prototype |
| Frame execution (modes, `APPROVE`, introspection) needs changes only in the VM, the executor and the pool | 60% | The spike added about 1,300 lines of main code across core, VM, receipts and the block codec, and none in the Bridge. Receipts are built in three places. Pool, RPC and network messages were out of scope and will also change. | 0.034 | 5% | WS8 audit size |
| Late-bound payer breaks parallel execution correctness | 50% | The miner executes first and assigns sublists from observed keys (verified) | 0.1 | 9% | None needed |
| Stage 1 of the pool policy is enough to launch | 50% | For: sponsored fees and batching for plain EOAs work in stage 1. Against: RSKIP-545 alone gives delegated EOAs both, and existing smart-wallet users are outside stage 1. Measured on mainnet, last 90 days: 1 user operation, 3 relayed transactions and 202 Safe executions in about 660,900 transactions, so few existing users are left out. | 2.5 | 72% | Whether there is demand for sponsored fees at all (49% in the log, after the mainnet holder data), and whether a wallet team needs contract senders at launch |
| A new-account surcharge of 14,000 gas is the right charge | 65% | RSKIP-29, a charge on account creation, was rejected in 2017. The reason is not recorded. | 0.65 | 55% | Ask Sergio why RSKIP-29 was rejected |

This table shows the current state. Every change of belief, including mistakes and corrections, is recorded in order in the [hypothesis log](hypothesis-log.md).

**Design questions raised by the code spike** (branch `frame-spike` on PR #3558, 15 passing tests, regtest only)

- **Bridge identity policy.** The Bridge authorises whatever the transaction adapter reports as sender. A naive adapter lets a `DEFAULT` frame pass a sender check. The adapter must report the frame's EVM caller.
- **Keyless peg-out.** A sender with no secp256k1 key reaches key recovery, halts, and pays the full frame gas limit with no reject event.
- **Gas constants.** The EIP's intrinsic cost of 12,000 and its calldata price assume repricing EIPs that Rootstock lacks. Used as written, a frame transaction is cheaper than a legacy one.
- **Free verification.** Without EIP-2929 access charges, default-code `VERIFY` frames use no execution gas.
- **Minimum gas price.** The spike did not enforce it for frame transactions.

**Decisions taken (16 November 2026)**

- **Compatibility.** Frame transactions should behave the same to the user on Rootstock as on Ethereum. What already differs between the chains (gas and fee values, encoding details, chain-specific contracts) stays different. The deviation register lists only behaviour that differs because of a frame-transaction design choice, with its reason.
- **Timing.** Track the moving draft now. Re-pin the spec at the start of each phase and record what changed.
- **Audience.** The rsk-core team is the final reader, so the RSKIP must be precise enough to implement from. Before that it is reviewed by the research team, Raul and Sergio, who need the design rationale. A public announcement comes much later and is outside this plan.

## Sequencing and deliverables

The first two phases of the original plan and the fee model are done. The remaining work runs in this order, and each step ends with a document saved to this project.

1. **Mempool and DoS (WS5).** Validation rules, limits on what `VERIFY` frames may read, admission of sponsored senders, price checks on pending transactions. Output: mempool policy draft.
2. **Bridge and sender identity (WS8).** Audit every sender and key read, fix the adapter policy, decide how keyless senders are handled. Output: sender-identity audit and Bridge change options.
3. **Existing work and use cases (WS9, WS6), with the base fee agreement.** Desk research, run alongside the two steps above. Output: intersection map, design priorities, a recorded decision on the base fee.
4. **Gap analysis (WS1, WS2, WS7).** Output: dependency matrix, annotated spec diff with the deviation register, upstream feedback list. Any hard blocker without a workaround is escalated with options.
5. **Execution and consensus (WS4), then the first draft RSKIP.** Receipt format, RPC, parallel execution. Output: rskj impact map and the draft. Status on 18 November: the [first full draft](draft-rskip-frame-transactions.md) is written, and the prototype passes 335 of 366 behaviour cases from Ethereum's draft tests, with the rest explained. RPC and parallel execution remain.
6. **Prototype consolidation.** Merge the three spike branches, add the pool and RPC, and measure DoS cost on the result. Output: one branch, test results, measurements.
7. **Final design.** Output: the revised RSKIP, a design rationale with cost estimate, the note for rsk-core, and feedback for the EIP authors.

## Sources

Pages opened on 16 November 2026. The spec page was read to character 100,000 of about 114,700, so the end of Rationale, Backwards Compatibility and part of Security Considerations are unread.

- [EIP-8141: Frame Transaction](https://eips.ethereum.org/EIPS/eip-8141)
- [eip8141.io overview](https://eip8141.io) and [mempool strategy](https://eip8141.io/mempool-strategy)
- [RSKIP-694: Network Upgrade Cardamom](https://research.rsk.dev/t/rskip-694-network-upgrade-cardamom/552)
- [RSKIP-546: Type 1 and Type 2 envelope formats](https://ips.rootstock.io/IPs/RSKIP546.html)
- [smishraIOV/frame-tx-helper](https://github.com/smishraIOV/frame-tx-helper)
- [TechTimes, 9 September 2026, on the Hegotá SFI decision](https://www.techtimes.com/articles/327061/20260909/ethereum-locks-protocol-that-eliminates-eth-requirement-gas-payments.htm) (secondary source; confirm against ACDE notes)

* [rsksmart/rskj](https://github.com/rsksmart/rskj) master at commit 36e3780: `VM.java`, `BridgeUtils.java`, `main.conf`, `reference.conf`

- Pinned commits (16 November 2026): EIP-8141 at ethereum/EIPs dc5d5fa (1 November 2026). rskj PR #3558 head 49db5f1 (210 files changed, includes RSKIP-543, 545 and 546 tests). RSKIPs master 09bc60d, PR #708 0ba113d, PR #709 a389ec2, PR #710 cf6ed30. powpeg-node b6df54a. rsk-powhsm df55641.
