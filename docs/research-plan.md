<!-- Source: https://claude.ai/artifact/1fNvU1WxbsDSTXDJrbFG7n | exported 2026-11-23 | links to sibling docs point at local files -->

# Research plan: Frame Transactions (EIP-8141) on Rootstock

*Claude, an AI model, wrote this plan in research sessions directed by Juraj Piar. The confidence figures are Claude's estimates. The priors and likelihood ratios reflect its judgement. The [hypothesis log](hypothesis-log.md) records the updates, including corrections and estimates reconstructed later. The research awaits independent review.*

## Goal and research questions

The project will deliver a draft RSKIP and a working rskj prototype for frame transactions on Rootstock. The plan assumes the decision to build both has been made. Five questions guide the work.

1. **Cost.** Which rskj subsystems change, and how much of that work is already scheduled through Cardamom?
2. **Feasibility gap.** Which parts of EIP-8141 port unchanged, which need adaptation, and which cannot work on Rootstock at all?
3. **Improvement.** Where does Rootstock's design (merge mining, no EIP-1559, no FOCIL or VOPS, the Bridge) allow a simpler or stronger variant than Ethereum's?
4. **Spec gaps.** Which open problems in the draft EIP does Rootstock inherit, and which can it sidestep or fix?
5. **Existing work.** Which RSKIPs or other Rootstock proposals overlap with EIP-8141?

Each answer needs a written finding, supporting evidence from the specification, rskj code or a prototype test, and a stated confidence level.

## Status on 2 December 2026

All nine workstreams have written findings, and the first full [draft RSKIP](rskip-frame-transactions.md) is ready for review. Against the pinned Ethereum reference tests, the prototype passed 335 of 366 behaviour cases. The [test record](../findings/FIXES-FINDINGS.md) accounts for the other 31. The main outstanding work includes review by other teams, RPC support, measurements of parallel execution and the second stage of transaction pool policy. Prototype work and measurements produced evidence earlier than expected, so the workstreams proceeded in a different order from the original plan.

| # | Workstream | Status | What is left |
| --- | --- | --- | --- |
| WS1 | Dependency gap | Covered by the required-EIPs table in the [deviation register](ws2-deviation-register.md): six of the thirteen EIPs have Rootstock drafts and seven have none | A comparison with the tree in frame-tx-helper |
| WS2 | Spec walk-through | The [deviation register](ws2-deviation-register.md) records 47 rules and the results of checks against Ethereum's tests. | Review the peer-to-peer messages covered by row 36. |
| WS3 | Fee and gas model | The [fee and gas note](ws3-fee-and-gas-model.md) sets out the design and measurements. | Agree on the base fee interpretation with the RSKIP-546 authors. Run a paired timing comparison for the legacy gas floor. |
| WS4 | Execution and consensus | The prototype implements receipt encoding, atomic batches, transient storage and all six introspection opcodes, with tests. See the [receipts note](ws4-receipts-transfer-logs-introspection.md) and the [draft RSKIP](rskip-frame-transactions.md), first written on 18 November and revised on 2 December. | Complete RPC presentation and gas estimation. Measure parallel execution under RSKIP-144. |
| WS5 | Mempool and DoS | The prototype implements and tests the core stage 1 admission rules. For coverage by rule, see the [stage 1 specification](frame-transactions-pool-policy.md#stage-1) and the [mempool and DoS note](ws5-mempool-and-dos-policy.md). | Measure the limits for stage 2. Ask rsk-core how miners receive transactions directly. Decide whether to add a stage 1b for the canonical paymaster. |
| WS6 | Use cases and alternatives | The [use cases note](ws6-ws9-existing-work-and-use-cases.md) ranks the use cases and reports mainnet usage. Observed use of sponsored fees was very low. Claude estimates a 72% chance that stage 1 is sufficient for launch. | Ask wallet teams whether they need contract accounts as senders. Assess demand for sponsored fees (estimated probability of material demand: 49%). |
| WS7 | Spec gap review | The internal [EIP gaps note](ws7-eip-gaps.md) records ambiguities in the specification. The EIP text was unchanged from the pinned version when checked on 17 November. | Read the rest of the discussion thread and the open pull requests. Decide whether to raise any findings upstream. |
| WS8 | Bridge and sender identity | The [audit](ws8-bridge-and-sender-identity-audit.md) and [Bridge team brief](bridge-team-brief.md) document the tests. The PowHSM emulator refused a frame receipt, an unsigned peg-out held up older ones, and the federation node process exited on both signing refusals tested. | The Bridge team needs to review the three proposed changes required for activation. Peg-outs with an explicit BTC destination need a separate RSKIP. |
| WS9 | Existing Rootstock work | The WS6 note lists overlapping RSKIPs in 21 rows and maps RIF Relay onto frames. | Establish why RSKIP-29 was rejected and RSKIP-239 deferred. |

**What the fee work changed for the rest of the plan**

- **Cost of validation.** In the worst cases measured on mainnet state, an uncached account read took 7 to 15 milliseconds. A transaction included in a block pays for that work. If a `VERIFY` frame fails before payment approval, the pool bears the cost. The existing sender-balance check would also reject a sponsored sender whose balance cannot cover the fee.
- **Agreement on the base fee.** All typed transactions need a consistent interpretation of the base fee. The two options are zero and the block's minimum gas price. The fee section of the RSKIP depends on agreement with the RSKIP-546 authors.
- **A second deliverable.** Three findings concern Rootstock's gas schedule as a whole and are outside this RSKIP: uncached reads and large-code loading are under-priced by existing opcodes, and the Bridge's peg-out path recovers a key twice. They go to rsk-core as a separate note.
- **Comparing gas costs.** Measured time per unit of gas varied by a factor of 75 across the reference operations. Compare frame entry with `CALL`, signature verification with `ecrecover`, and a frame transaction with its legacy equivalent. Profile the prototype code before relying on its timings. A defect in the initial prototype distorted several results.

<a id="baseline-eip-8141-as-of-today"></a>

## EIP-8141 baseline at the pinned revision

The baseline is the draft EIP at commit `dc5d5fa` (1 November 2026). At the initial review on 16 November, press reports placed it at “Scheduled for Inclusion” in Hegotá on 27 August 2026 and projected mainnet activation in 2027. The review did not verify that schedule against a primary source. Constants and mempool rules can change, so each finding must cite the specification commit it uses.

| Area | Pinned draft |
| --- | --- |
| Envelope | Type `0x06`. Payload: `chain_id, nonce, sender, frames, signatures, fees, blob_versioned_hashes`. Up to 64 frames. |
| Frame | `[mode, flags, target, limits, value, data]`, with separate execution and state gas limits. |
| Modes | In `DEFAULT`, the caller is `ENTRY_POINT`. A `VERIFY` frame runs static validation code and can approve execution or payment through `APPROVE`. In `SENDER`, the caller is `tx.sender` and the frame may carry value. |
| Opcodes | `APPROVE` 0xaa, `TXPARAM` 0xb0, `FRAMEDATALOAD` 0xb1, `FRAMEDATACOPY` 0xb2, `FRAMEPARAM` 0xb3, `SIGPARAM` 0xb4, `SIGDATACOPY` 0xb5. |
| Signatures | Protocol-validated list: `ARBITRARY`, `SECP256K1`, `P256`. Codeless EOAs get default verification code. |
| Fees | The field `max_fee` gives the total budget in wei, alongside a priority fee per unit of gas. The target that approves payment pays the fee. The sender's nonce increases when `APPROVE` approves payment. |
| Receipt | Per-frame status, gas and logs. No transaction-level status. |
| Requires | EIPs 1559, 2718, 2780, 3529, 3607, 4844, 7594, 7702, 7708, 7778, 7825, 7976, 8037. |
| Mempool | The EIP's restrictive tier caps validation at 100,000 gas, limits storage reads to the sender's storage and bans certain opcodes. Draft ERC-8421 describes the expansive tier. |

At the initial review, the [mempool strategy page](https://eip8141.io/mempool-strategy) listed ten open problems. The most relevant were the disputed cap of 100,000 gas for validation, the stalled canonical paymaster, the limit of one pending transaction per sender, and differences in receipts and RPC responses across devnet clients.

## Rootstock differences that matter

This comparison uses rskj master at commit `36e3780` (16 November 2026). At that baseline, several of the thirteen required EIPs lacked an active Rootstock equivalent, including EIP-1559 and EIP-4844. The fee and mempool sections also assume Ethereum infrastructure that Rootstock lacks. Rows marked “Verified” cite the code, configuration or additional evidence used.

| Difference | Effect on EIP-8141 | Evidence |
| --- | --- | --- |
| Bridge reads the `Transaction` object | Authorisation uses `rskTx.getSender()`. The BTC peg-out address comes from `tx.getKey()`, the recovered ECDSA key. Calls from `InternalTransaction` are rejected. A frame transaction may carry no secp256k1 key, and value is per frame. The Bridge very likely needs a change. | Verified: `BridgeUtils.java:455`, `:498`. Other `getSender` sites reported by reviewers. |
| Typed transactions and EIP-7702 are proposed for Cardamom (RSKIP-543, 545, 546), all Draft | The prototype needs these as its base. Cardamom has no mainnet height yet (cardamom1000 = -1 in main.conf). Type byte `0x06` is undefined in RSKIP-543's standard typed range, so it is free (PR #708). Rootstock-only types sit under a 0x02 prefix. | [RSKIP-694](https://research.rsk.dev/t/rskip-694-network-upgrade-cardamom/552) |
| No EIP-1559 fee market. Type 2 uses `min(maxFee, maxPriorityFee)` as gas price. | `max_fee`, base fee checks, burn and `GASPRICE` need redefinition. `BASEFEE` already returns the minimum gas price (RSKIP-412), a candidate anchor for `max_fee`. | [RSKIP-546](https://ips.rootstock.io/IPs/RSKIP546.html). `BASEFEE` verified at line 1098 of `VM.java`. |
| Minimum gas price set by miners per block | Admission and sponsor balance checks are unclear when the payer is only known at `APPROVE`. | Open |
| REMASC fee distribution, upfront charge | Fees are credited to the REMASC address at finalisation. rskj debits the sender for `gasPrice * gasLimit` before execution, while frames charge at `APPROVE`. How deep the executor change goes is open. | Verified: `TransactionExecutor.java` line 606. |
| Parallel execution (RSKIP-144) is testnet-only | The miner assigns sublists from the keys each transaction reads and writes, so a late payer is one more written key. A busy sponsor serialises its transactions. The sublist gas limit caps a single transaction. | Verified: `reed810 = -1` in `main.conf`. Mechanism verified in `ParallelizeTransactionHandler`. |
| `0xaa` was `TXINDEX` | RSKIP-191 disabled it at Iris (mainnet block 3,614,800), so `APPROVE` can take `0xaa` behind an activation height. Check deployed bytecode that contains `0xaa` and historical replay. `0xb0` to `0xb5` are free. | Verified: `VM.java:1968`, `main.conf` |
| Per-frame receipts, no transaction status | RPC clients and indexers break. PowHSM firmware parses the receipt of the peg-out creation transaction to a fixed RLP depth of 4. Frame receipts nest logs deeper, so the HSM would reject one. Refund peg-outs are created inside `registerBtcTransaction`, which anyone can call, so a frame transaction can reach this path. Confirmed by test on 18 November (see the Bridge audit). An earlier version of this row said only a federator could trigger it, which was wrong. | Verified: auth\_receipt.c in rsk-powhsm, ReleaseCreationInformationGetter in powpeg-node |
| Access lists are charged but ignored. No warm/cold pricing. | Access costs are flat, so the access journal and `ORIGIN` warm/cold rules reduce to nothing. | RSKIP-546. Warm/cold is a working assumption in [frame-tx-helper](https://github.com/smishraIOV/frame-tx-helper). |
| No blobs (EIP-4844, 7594) | The original choice was to keep the field empty or drop it. The draft RSKIP retains `blob_versioned_hashes` for encoding compatibility and requires it to be empty. | Initial assumption in frame-tx-helper. See the [draft RSKIP](rskip-frame-transactions.md#transaction-format) for the rule. |
| No FOCIL, VOPS or proposer-builder separation | Much of the restrictive tier's motivation disappears. DoS stays, and now includes block-template cost for merge miners. | Inference |
| Block gas limit is 10,000,000 | `TX_MAX_GAS_LIMIT` of 16,777,216 exceeds a block. Validation gas caps need rescaling. | `reference.conf` line 538 still says 6,800,000 and is stale. Live value 0x989680 from public-node.rsk.co, 16 November 2026. |

## Workstreams

Nine workstreams cover the five research questions. WS1 starts from the dependency mapping in [frame-tx-helper](https://github.com/smishraIOV/frame-tx-helper). That repo is treated as informative and unverified, so its findings are checked before reuse.

| # | Workstream | Method | Output |
| --- | --- | --- | --- |
| WS1 | Dependency gap | Rebuild the transitive dependency tree from the pinned spec and compare it with the 33-EIP tree in frame-tx-helper. Classify each as hard, soft or irrelevant for Rootstock, with rskj code references. | Dependency matrix |
| WS2 | Spec walk-through | Read the pinned specification section by section. For each rule, record whether it applies unchanged, needs adaptation or cannot apply on Rootstock. Log each difference a user would notice. | Annotated spec diff and deviation register |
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

**Tests planned for the first pass**

- The sponsored approve-and-swap flow from eip8141.io (sender `VERIFY`, sponsor `VERIFY`, two `SENDER` frames, sponsor post-op)
- Request a Bridge peg-out from a `SENDER` frame. The initial expectation was that the Bridge would need to change first. The prototype subsequently succeeded with a secp256k1 sender.
- Adversarial validation frames to measure node cost per rejected transaction
- Cross-check of behaviour against the [ethrex demo](https://demo.eip-8141.ethrex.xyz/) where the rules are unchanged

## Hypotheses and decisions

Each row gives a prior, the evidence considered, the combined likelihood ratio (LR) and the confidence recorded in the research log. Bayes' rule gives posterior odds = prior odds × LR. An LR of 1 leaves the odds unchanged. The ratios reflect judgement. Some priors were reconstructed after the evidence was available, and some recorded estimates were rounded or capped. The [hypothesis log](hypothesis-log.md) explains those choices.

| Hypothesis | Prior | Evidence so far | LR | Recorded confidence | Next check or decision |
| --- | --- | --- | --- | --- | --- |
| The fee section needs a Rootstock-specific rewrite | 90% | Done in WS3. The EIP's formulas are kept, and the base fee, the constants and the gas dimensions are replaced. Tested on a branch. | 20 | 99% | A plan to adopt EIP-1559 on Rootstock |
| Per-frame receipts break a federation or HSM consumer | 50% | PowHSM firmware accepts typed receipts only for types `0x01` to `0x04`, with logs in the fourth field. Refunds of rejected peg-ins are created inside `registerBtcTransaction`, which anyone can call, and the node passes the caller's receipt to the PowHSM. A frame transaction there yields a peg-out that cannot be signed. Confirmed on 18 November on the prototype and the firmware emulator. The stuck peg-out also holds back older ones, and each signing attempt ends the federation node's process, again after a restart (both tested). | 34 | 97% | Emulator test complete. The Bridge team still needs to review the blocking behaviour. |
| Blobs can be left out without loss | 90% | None gathered. Capped at 80% as an inferred claim. | 0.44 | 80% | Activation of EIP-4844 via RSKIP-558 |
| Sponsored transactions lose parallelism under RSKIP-144, if it reaches mainnet | 50% | A transaction that writes a key already written joins that sublist, or the sequential one on conflict (verified). Every sponsored transaction writes the sponsor's balance. | 8 | 89% | Measure on the prototype |
| Bridge code must change to accept frame senders | 35% | Spike Q1: a secp256k1 sender pegs out with no edits under the Bridge package. Keyless senders halt with no reject event. WS8 audit: the cheapest guard against unsignable refund peg-outs is for the Bridge to refuse two methods from frame transactions. | 12 | 85% | Bridge team review of the launch set in the WS8 note: refuse two methods from frame transactions, clean rejection of keyless peg-outs, explicit test for senders with code |
| `0xaa` can be reused for `APPROVE` behind an activation height | 30% | `TXINDEX` throws invalid opcode since Iris. Spike Q5: gating works and pre-activation blocks replay with identical state roots, receipt roots and hashes. | 28 | 92% | Scan deployed bytecode for `0xaa` |
| Two-dimensional gas (EIP-8037) can collapse to one limit per frame | 60% | Tested: one pool per frame, with both limits accepted and added together. | 8 | 92% | WS3 fee design |
| Rootstock can run a looser public mempool policy than Ethereum's restrictive tier | 65% | Against: an uncached account read took 7 to 15 ms on mainnet state, and a failed `VERIFY` frame is never paid for. The tested stage 1 policy had to be stricter than the EIP in four places. | 0.0875 | 14% | Measure DoS costs on the consolidated prototype using the WS5 design |
| Frame execution (modes, `APPROVE`, introspection) needs changes only in the VM, the executor and the pool | 60% | The initial prototype added about 1,300 lines of production code across core, the VM, receipts and the block codec, with no Bridge edits. Three places in rskj build receipts. The initial work excluded the pool, RPC and network messages. The pool has since changed, RPC work remains, and the network impact still needs review. | 0.034 | 5% | WS8 audit size |
| Identifying the payer during execution makes parallel execution incorrect | 50% | The miner first executes the transaction, then assigns it to a sublist based on the keys it accessed (verified in code). | 0.1 | 9% | None needed |
| Stage 1 of the pool policy is enough to launch | 50% | For: sponsored fees and batching for plain EOAs work in stage 1. Against: RSKIP-545 alone gives delegated EOAs both, and existing smart-wallet users are outside stage 1. The 90-day mainnet sample recorded 1 user operation, 3 relayed transactions and 202 Safe executions against about 402,000 ordinary transactions. This suggests little existing activity would be excluded. The counts measure activity, not unique users. | 2.5 | 72% | Whether there is demand for sponsored fees at all (49% in the log, after the mainnet holder data), and whether a wallet team needs contract senders at launch |
| A new-account surcharge of 14,000 gas is the right charge | 50% | For: 14,000 is the smallest figure at which a batch never creates accounts for less than 21,000 each. Against: timing shows no cost difference, pricing the state growth gives 9,000 to 12,600, and RSKIP-29, a charge on account creation, was rejected in 2017 for a reason that is not recorded. Re-derived on 2 December (log row 84). The earlier 65% prior had no basis. | 0.96 | 50% | Ask Sergio why RSKIP-29 was rejected |
| Rootstock should keep the EIP's receipt encoding in consensus | 45% | Against: a Rootstock layout was built at all three receipt sites. The per-frame view was rebuilt in every case, and the PowHSM emulator accepted it with two small firmware changes. | 0.3 | 20% | The Bridge team's view on the firmware change |
| Any HSM refusal on a sign call ends the federation node | 70% | The signer's error handling suggests that any signing refusal ends the process. Tests reproduced the exit for two kinds of refusal using test doubles and no physical device. | 4.75 | 90% | Bridge team, on a real federator setup |
| No transfer log at launch is the right position | 60% | EIP-7708 applies to every value transfer on Ethereum, so a log for frames alone would be a third behaviour. An argument, not a test. | 1.6 | 70% | Ask an indexer or wallet team |
| The state-gas stand-in values are the right choice | 60% | The alternatives, zeros or a halt, break account code written for Ethereum (reasoned, not run). The reference cases that pass confirm little. | 1.65 | 70% | Run a reference smart-account implementation on the prototype |
| The prototype matches Ethereum's reference on every behaviour the register marks as the same | 50% | First run: 312 of 366 cases pass and every difference is explained. After fixes: 335 pass with no regression. Balances, gas and state roots are not compared. | 7.6 | 88% | Compare gas and state roots where the rules are the same |

This table shows the current state. Every change of belief, including mistakes and corrections, is recorded in order in the [hypothesis log](hypothesis-log.md).

**Design questions raised by the code spike** (branch `frame-spike` on PR #3558, 15 passing tests, regtest only)

- **Bridge identity policy.** The Bridge authorises whatever the transaction adapter reports as sender. A naive adapter lets a `DEFAULT` frame pass a sender check. The adapter must report the frame's EVM caller.
- **Keyless peg-out.** A sender with no secp256k1 key reaches key recovery, halts, and pays the full frame gas limit with no reject event.
- **Gas constants.** The EIP's intrinsic base cost of 12,000 gas assumes repricing that Rootstock has not adopted. Calldata byte prices already agree. Without the legacy floor, the EIP's formula priced a call carrying no value below its legacy equivalent. The [fee and gas note](ws3-fee-and-gas-model.md) gives the comparison.
- **Verification cost.** In the initial prototype, default-code `VERIFY` frames used no execution gas because Rootstock lacks EIP-2929 access charges. The draft now charges 700 gas to enter a frame when its target differs from the sender. In stage 1, this applies to the separate payer's `VERIFY` frame in a sponsored transaction. A self-paying sender's `VERIFY` frame targets the sender and incurs no entry charge.
- **Minimum gas price.** The spike did not enforce it for frame transactions.

**Decisions taken (16 November 2026)**

- **Compatibility.** Users should see the same frame transaction behaviour on Rootstock as on Ethereum, apart from existing differences in gas and fee values, encodings and chain-specific contracts. The plan called for the deviation register to explain each difference introduced by a frame transaction design choice.
- **Timing.** Track the moving draft now. Re-pin the spec at the start of each phase and record what changed.
- **Audience.** The rsk-core team needs enough detail to implement the RSKIP. The research team, Raul and Sergio will review it first and need the rationale for each design choice. A public announcement is outside the scope of this plan.

## Sequencing and deliverables

The sequence below was set out on 17 November. Steps 1 to 5 have produced written findings. Several items remain open, including agreement on the base fee in step 3, the dependency comparison in step 4, and RPC work and parallel execution measurements in step 5. The status table gives the outstanding work by workstream. Step 6 is under way and step 7 remains. Each step produces a document for this project.

1. **Mempool and DoS (WS5).** Validation rules, limits on what `VERIFY` frames may read, admission of sponsored senders, price checks on pending transactions. Output: mempool policy draft.
2. **Bridge and sender identity (WS8).** Audit every sender and key read, fix the adapter policy, decide how keyless senders are handled. Output: sender-identity audit and Bridge change options.
3. **Existing work and use cases (WS9, WS6), with the base fee agreement.** The desk research ran alongside steps 1 and 2. The planned outputs were a map of overlapping work, design priorities and a recorded decision on the base fee. That decision is still open.
4. **Gap analysis (WS1, WS2, WS7).** Output: dependency matrix, annotated spec diff with the deviation register, upstream feedback list. Any hard blocker without a workaround is escalated with options.
5. **Execution and consensus (WS4), then the first draft RSKIP.** Receipt format, RPC, parallel execution. Output: rskj impact map and the draft. Done on 18 November, except RPC and the parallel execution measurement. The [draft RSKIP](rskip-frame-transactions.md) was revised on 2 December.
6. **Prototype consolidation.** Branch `fixes-spike` already carries the fee, pool, receipt and conformance work. Add RPC and measure DoS cost on it. Output: test results, measurements.
7. **Final design.** Deliver the revised RSKIP, a design rationale with a cost estimate, the note for rsk-core and candidate feedback for the EIP authors. WS7 leaves the decision to send feedback open.

## Sources

These sources were consulted on 16 November 2026. That first reading covered 100,000 of the specification's roughly 114,700 characters. It did not cover the end of Rationale, Backwards Compatibility or part of Security Considerations.

- [EIP-8141: Frame Transaction](https://eips.ethereum.org/EIPS/eip-8141)
- [eip8141.io overview](https://eip8141.io) and [mempool strategy](https://eip8141.io/mempool-strategy)
- [RSKIP-694: Network Upgrade Cardamom](https://research.rsk.dev/t/rskip-694-network-upgrade-cardamom/552)
- [RSKIP-546: Type 1 and Type 2 envelope formats](https://ips.rootstock.io/IPs/RSKIP546.html)
- [smishraIOV/frame-tx-helper](https://github.com/smishraIOV/frame-tx-helper)
- [TechTimes, 9 September 2026, on the Hegotá SFI decision](https://www.techtimes.com/articles/327061/20260909/ethereum-locks-protocol-that-eliminates-eth-requirement-gas-payments.htm) (secondary source; confirm against ACDE notes)

- [rsksmart/rskj](https://github.com/rsksmart/rskj) master at commit `36e3780` (`VM.java`, `BridgeUtils.java`, `main.conf`, `reference.conf`)

- Pinned commits (16 November 2026): EIP-8141 at ethereum/EIPs dc5d5fa (1 November 2026). rskj PR #3558 head 49db5f1 (210 files changed, includes RSKIP-543, 545 and 546 tests). RSKIPs master 09bc60d, PR #708 0ba113d, PR #709 a389ec2, PR #710 cf6ed30. powpeg-node b6df54a. rsk-powhsm df55641.
