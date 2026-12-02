<!-- Source: https://claude.ai/artifact/JGaSCPC2kjKCiTUD2hQfU7 | exported 2026-11-23 | links to sibling docs point at local files -->

# Mempool and DoS policy for frame transactions on Rootstock (WS5)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Proposal in brief

Start with a public pool that never runs contract code before payment is approved. It admits only frame transactions whose validation the protocol itself defines: a sender with no code, paying for itself or sponsored by another account with no code. Everything else stays valid in blocks and reaches miners directly. A second stage can add bounded contract validation once its limits are measured.

Stage 1 has been implemented on a spike branch and tested. The tests confirmed the rules and exposed three gaps, which are now closed in the policy below. Stage 2 is untested.

| Rule | Proposal | Confidence |
| --- | --- | --- |
| What the public pool admits | Stage 1: protocol-defined validation only (codeless sender, codeless payer). Stage 2: contract validation under hard read limits. | Medium to high for stage 1 as a starting point |
| Contract paymasters | Outside the public pool in stage 1 | Medium |
| Who must afford the transaction | The payer. Reserve each payer's balance against the summed `max_cost` of its pending transactions. | High |
| Pending transactions per sender | One frame transaction, no nonce gaps, as rskj already does for delegated accounts | Medium |
| Pending transactions per sponsor | A cap, 16 to start, matching rskj's account slots | Low to medium, the number is a guess |
| Rate limit | Charge rskj's existing quota to the payer as well as the sender | Medium to high |
| Replacement | Same sender and nonce, with both fee fields raised by rskj's existing 40% bump | Medium |
| Price checks | The existing minimum and 80 times ceiling, applied to the transaction's own gas price | High, given a zero base fee |
| Contract validation limits, stage 2 | Caps on distinct storage slots and contracts read, as well as gas | Low, needs measurement |
| Expiry verifier frame | Leave out of stage 1 | Medium |
| Miner behaviour | Evict a frame transaction from the pool when its validation fails while building a block. rskj today evicts only transactions that throw. | Medium to high. The gap was found by test. |

## Threat model

A legacy transaction is charged before it executes. A frame transaction is charged only when one of its frames approves payment, so the work done up to that point is free if approval never comes. Five attacks follow from that.

| # | Attack | What it costs the node | What it costs the attacker |
| --- | --- | --- | --- |
| 1 | **Unpaid validation at admission.** Send transactions whose `VERIFY` frame does expensive work and then fails. | The work, on every node that receives it | Nothing |
| 2 | **Unpaid validation at block building.** Get a transaction admitted that later fails to approve. | The work, once per miner per attempt | Nothing |
| 3 | **Mass invalidation.** Fill the pool with valid transactions that all depend on one piece of state, then change it. | Bandwidth and pool space for all of them, then attack 2 for each | One transaction |
| 4 | **Free senders.** Use a sponsor to pay, so each transaction can come from a fresh address with no balance. | Per-sender limits and quotas stop working | Nothing per sender |
| 5 | **Uncached reads.** Make validation read accounts or storage that are not in the node's cache. | 7 to 15 milliseconds per read in the worst case measured on mainnet state | The gas price of a read, or nothing if validation fails |

Attack 5 is why gas caps alone do not bound attack 1 and 2 on Rootstock. A read costs 200 to 700 gas, so 100,000 gas of validation can hold between about 140 and 500 of them. At the measured worst case that is one to several seconds of work for one unpaid transaction.

Rootstock has one advantage here. The EIP's authors list inconsistent policy across clients as an open problem, since a transaction one client relays and another rejects damages propagation. Rootstock has a single client, so one policy applies everywhere by default.

## What EIP-8141 specifies

Read from the spec at ethereum/EIPs commit `dc5d5fa`, section Mempool. These rules are policy for relaying and are separate from consensus. A transaction outside them is still valid in a block.

- **Scope.** The rules cover the validation prefix: the frames up to and including the one that sets the payer. Later frames are unrestricted.
- **Recognised shapes.** Four prefixes: the sender verifies and pays; a deploy frame then the same; the sender verifies and a second frame pays; a deploy frame then the same. No `VERIFY` frame may follow the prefix.
- **Work limit.** Signature validation plus the prefix's execution limits must not exceed 100,000 gas (`MAX_VERIFY_GAS`).
- **Trace rules.** The node simulates the prefix and rejects on a revert, a missing `APPROVE`, a banned opcode, a state write, a storage read outside the sender, or a call to an address with no code. Banned opcodes include `BALANCE`, `TIMESTAMP`, `NUMBER`, `GASPRICE`, `BASEFEE` and `COINBASE`.
- **Direct evaluation.** A frame whose target has no code runs protocol-defined default code. When every frame in the prefix is of that kind, the node may evaluate it without simulation. Its state dependencies are then the sender's code hash, nonce and balance, and the payer's code hash and balance.
- **Paymasters.** A canonical paymaster contract, recognised by its code, may sponsor many transactions because its funds can only leave after a delay. Any other paymaster contract may have one pending transaction. A sponsor with no code is not treated as a paymaster.
- **Reservation.** For every payer, the summed `max_fee` of its pending transactions must not exceed its balance.
- **One per sender.** A node keeps at most one pending frame transaction per sender. A replacement uses the same nonce and raises both fee fields, conventionally by 10%.
- **Revalidation.** After each block the node re-simulates the transactions whose recorded dependencies changed.
- **Block producers.** A producer should bound the unpaid work it spends on one transaction and may evict it after repeated failures to approve.

The EIP's own strategy page lists open problems that bear on this: the 100,000 cap is contested, the canonical paymaster's code is not settled, and concurrency is limited to one pending transaction per sender.

## What rskj does today

Read from rskj PR #3558 head `49db5f1`. The pool never executes a transaction when admitting it. Every check uses the transaction's fields and the sender's account.

| Topic | Current rule | Where |
| --- | --- | --- |
| Admission checks | Size up to 128 kB, gas limit within the block or sublist limit, intrinsic gas covered, nonce within range, minimum gas price, gas price at most 80 times the minimum | `TxPendingValidator` and its steps |
| Sender balance | Must cover value plus gas for the new transaction and all the sender's pending ones | `TransactionPoolImpl.senderCanPayPendingTransactionsAndNewTx` |
| Per-sender slots | 16 pending transactions guaranteed per account. Future nonces are queued. | `transaction.accountSlots` |
| Delegated accounts | One transaction in the pool and no nonce gap, for a sender with RSKIP-545 delegated code | `rejectIfDelegatedAccountCannotBeAccepted` |
| Replacement | Same sender and nonce, gas price at least 40% higher | `transaction.gasPriceBump` |
| Rate limit | A per-sender quota of virtual gas that refills over time and is weighted by gas limit, size, price and nonce. An account's first transaction is always accepted. | `TxQuotaChecker` |
| Expiry | A pending transaction is removed after 10 blocks or 650 seconds | `transaction.outdated.*` |
| Block building | The miner executes each selected transaction. One that throws is evicted from the pool. One that returns invalid is skipped and stays pending, to be tried again on the next template. | `BlockExecutor.executeForMining`, `BlockToMineBuilder` |
| Block validation | A block containing an invalid transaction is invalid | `BlockExecutor` |
| Pending state for RPC | Executes all pending transactions on demand. The pending nonce is computed without execution. | `PendingState` |

One of these already fits frame transactions: the delegated-account rule is the same restriction the EIP places on frame senders, for the same reason. The miner's behaviour does not fit. An earlier draft of this note said the miner drops a transaction on its first failure. Testing showed that holds only for transactions that throw, so an invalid frame transaction would be re-executed on every template.

## Mismatches

Three of the EIP's pool rules need machinery rskj does not have: simulation, access tracing and accounting per payer. Two already exist in rskj in another form.

| EIP-8141 rule | Rootstock today | Consequence |
| --- | --- | --- |
| Simulate the validation prefix at admission | The pool never executes code | Contract validation needs execution and tracing in the pool, which is new machinery |
| 100,000 gas work limit | No warm or cold pricing, so gas does not bound uncached reads | The limit is too loose on its own. Reads need their own caps. |
| Reads restricted to the sender's storage | Nothing equivalent | Needs a tracer that records every storage and account access |
| Sender need not hold funds | Pool requires the sender to afford the transaction | A sponsored sender is rejected as it stands |
| Reservation per payer | Balance check per sender only | Needs pool accounting keyed on the payer |
| One pending transaction per sender | Same rule exists for delegated accounts | Reuse it |
| Replacement bump of 10% on both fee fields | 40% on the gas price | Keep rskj's 40% and apply it to both fields |
| Canonical paymaster contract | Not deployed, and its code is unsettled upstream | Nothing to recognise yet |
| Expiry verifier contract at a fixed address | Not deployed | The EIP itself notes this is a problem off mainnet. rskj already expires pending transactions. |
| Quota per sender | First transaction from a new account always passes | Sponsored fresh senders would bypass the rate limit |
| Price depends on the block's base fee | One gas price per transaction | With a zero base fee the existing price checks and miner ordering apply unchanged. With the minimum gas price as base fee they all need the block's value. |
| Motivated partly by FOCIL and VOPS | Neither exists on Rootstock | The four-slot state restriction has no purpose here. The DoS motivation remains. |

## Proposed policy

### Stage 1: protocol-defined validation only

The public pool admits a frame transaction only if all of the following hold.

1. **Shape.** The validation prefix is one `VERIFY` frame on the sender approving execution and payment, or one on the sender approving execution followed by one on the payer approving payment. No deploy frame, no atomic batch flag in the prefix, and no `VERIFY` frame after it.
2. **No code.** The sender's account has no code and no delegation. The same holds for the payer when it is a different account.
3. **Signatures.** The sender's secp256k1 signature is at index 0. A separate payer's is at index 1. Both are checked at admission.
4. **Nonce.** The nonce is the sender's next one, and the sender has no other transaction in the pool.
5. **Funds.** The payer's balance, less what is reserved for its other pending frame transactions, covers this transaction's `max_cost`.
6. **Sponsor cap.** A payer that is not the sender has at most 16 pending sponsored transactions.
7. **Existing limits.** Size up to 128 kB, `max_gas` within the block or sublist limit, gas price between the minimum and 80 times the minimum.
8. **Quota.** The existing virtual gas quota is charged to the payer as well as the sender, and the free pass for an account's first transaction does not apply to a sponsored sender.

Admission then costs one or two signature checks and one or two account reads. A legacy transaction costs one of each. No contract code runs, so attacks 1, 2 and 5 are removed by construction. Attack 3 is bounded by the reservation and the two caps: a sponsor that empties its balance invalidates at most 16 transactions, the same as a legacy sender with 16 pending. Attack 4 is closed by charging the payer's quota.

**What stage 1 covers.** Batching by ordinary accounts. Sponsored transactions where the sponsor is an ordinary account that signs each one. Gas paid in tokens, in the form the EIP calls public: the user's frame transfers tokens to the sponsor, and the sponsor accepts the risk that the transfer fails.

**What it leaves out.** Smart-account senders, including passkey and multisignature wallets. Contract paymasters, including any that check a token balance before paying. Deploy frames. These remain valid in blocks and need a direct route to a miner.

**Rules added after testing.**

- **Reservations bind the payer's own transactions.** A legacy transaction from an account that is paying for pending frame transactions is admitted only if its balance still covers them. Without this, one transfer by a sponsor invalidated all 16 of its pending transactions, and the pool noticed only at the next block.
- **One transaction per frame sender, of any type.** A sender with a pending frame transaction cannot add a legacy one, except as a replacement at the same nonce. The spike enforced the limit on frame transactions only.
- **The pay frame must carry enough gas.** Its limit has to cover the 700 gas entry charge, or it would halt in a block and invalidate the transaction.
- **Which to drop.** When a payer can no longer cover all its pending transactions, keep them in order of gas price while the sum fits and drop the rest.

**At block building.** Before executing a frame transaction taken from the pool, the miner re-checks that the sender and payer still have no code, and drops the transaction if they do. A sender could gain delegated code between admission and inclusion through an RSKIP-545 transaction, and its validation would then run that code. The test confirmed the code never runs. The miner also evicts any frame transaction whose validation fails during the build. Both checks must be on the mining path used on mainnet. The spike hooked only the path used with parallel execution, which mainnet does not run.

### Stage 2: bounded contract validation

Stage 2 admits a sender or payer with code by simulating the prefix under a tracer, following the EIP's trace rules. Rootstock needs three additions.

- **Read caps as well as a gas cap.** A limit on distinct storage slots read and on distinct contracts whose code is loaded. The numbers come from measurement, set so that the worst unpaid validation costs no more than a chosen small multiple of admitting a legacy transaction.
- **No native contracts.** Calls to the Bridge, REMASC and other native contracts are banned in the prefix. They read mutable state the tracer cannot see.
- **Contract paymasters.** One pending transaction per paymaster, as in the EIP, until a canonical paymaster exists upstream.

### Rules common to both stages

- **Reservation amount.** With a zero base fee, `max_cost` is fixed by the transaction, so that is what is reserved. If the base fee is the block's minimum gas price, reserve `max_fee`.
- **Replacement.** Same sender and nonce, with `max_fee` and `max_priority_fee_per_gas` each at least 40% higher. The payer may change, and the reservation moves with it.
- **Revalidation.** After each block, drop pending frame transactions whose sender nonce has moved, whose sender or payer has gained code, or whose payer can no longer cover what is reserved. In stage 1 this is a few account reads and no execution.
- **Expiry.** rskj's existing removal after 10 blocks or 650 seconds applies. The EIP's expiry verifier frame is not recognised in stage 1.
- **Local policy.** A node can be configured to accept frame transactions outside these rules from its own RPC without relaying them, which gives a miner a way to take them directly.

## Open questions

| Question | Current lean | What would settle it |
| --- | --- | --- |
| Is stage 1 enough to launch with? | Yes, 65%. It covers batching and signed sponsorship without new pool machinery. | The use-case ranking in WS6, in particular how much smart-account and token-paymaster demand exists on Rootstock |
| Do miners have a workable direct route for transactions outside the public pool? | Unknown | How Rootstock's mining pools take transactions today. A question for rsk-core. |
| Sponsor cap of 16 | Low confidence | Expected sponsor volume, for example from RIF Relay usage |
| One pending frame transaction per sender, or rskj's 16 slots for codeless senders | One, 60%. A codeless sender's validity depends only on nonce and balance, so slots would be safe, but one rule for all frame senders is simpler. | Whether wallets need to queue frame transactions |
| Stage 2 limits | Not set | Worst-case validation time under candidate caps, measured on mainnet state |
| Does reading the sender's own storage need a cap if the account is already loaded? | Yes. Each slot is a separate trie read. | Same measurement |
| Keep the 40% bump or adopt the EIP's 10% | 40%, 70%. It is rskj's existing rule. | A decision by rsk-core |
| Cost of revalidation after each block | Acceptable for now: 11 to 13 microseconds per pending transaction, so about 65 ms under the pool lock with 5,000 pending | An index by sender and payer, so only transactions a block touched are rechecked |
| Recognise the expiry verifier frame | No in stage 1, 65% | Whether wallets rely on it on Ethereum |
| Which base fee reading | Zero, 65%, from the fee note | Agreement with the RSKIP-546 authors. A zero base fee keeps every price check in the pool unchanged. |

## Test results

Claude Code implemented stage 1 on branch `pool-spike`, with a zero base fee. The full record is `POOL-FINDINGS.md` in that worktree. The pool changes are about 500 lines in nine files, and all 826 existing and earlier tests still pass. Timings ran on the amd64 server with the native signature library, in two runs that agree within 3%.

| Check | Result |
| --- | --- |
| Each of the eight rules, replacement and revalidation | Pass, with the rejection reason asserted for each |
| Sponsored sender with no account | Admitted, mined by the real miner, and the sponsor paid |
| Contract sender that approves | Rejected by the pool, accepted in a block built directly |
| Sponsor empties its balance | 16 pending transactions become invalid, as designed. The pool did not notice until the next block, and each template re-executed all 16. |
| 1,000 fresh senders against one sponsor | 16 admitted. The sponsor cap stops the rest, and the payer's quota stops most of them earlier for a new sponsor. |
| Sender gains delegated code in the same block | Dropped before execution. The delegated code never ran. |
| Admission time, self-paying frame transaction | 0.93 to 0.94 times a legacy transfer |
| Admission time, sponsored frame transaction | 1.36 to 1.38 times a legacy transfer, about 108 microseconds more, mostly the second signature |
| Revalidation after a block | 11 to 13 microseconds per pending transaction |
| Unpaid work for one invalid sponsored transaction at block building | About 270 microseconds |

The last figure is the measure of stage 1. The worst unpaid work an attacker can cause is a fraction of a millisecond per transaction, against milliseconds to seconds if contract validation were allowed. About half of it is two signature recoveries that a real implementation would take from the signature cache.

The comparison with an invalid legacy transaction could not be made cleanly. The legacy path logs heavily when a sender cannot pay, which split its timings into two clusters.

Not tested: a legacy transaction arriving from a sender with a pending frame transaction, the pending-state execution used by RPC, and gossip between nodes whose quota state differs. Stage 2 calibration has not been run.

One known weakness remains in the quota rule. The payer is charged before the sender's own quota is checked, and rskj's quota has no refund. A sender that fails its own quota still costs the sponsor quota.

## Sources

Read on 17 November 2026 at the pinned commits.

- [EIP-8141](https://github.com/ethereum/EIPs/blob/master/EIPS/eip-8141.md) at ethereum/EIPs `dc5d5fa`: Mempool, Default code
- [EIP-8141 mempool strategy](https://eip8141.io/mempool-strategy), for the open problems
- [rskj PR #3558](https://github.com/rsksmart/rskj/pull/3558) head `49db5f1`: `TransactionPoolImpl.java`, `TxPendingValidator.java` and its validator steps, `TxQuotaChecker.java`, `TxVirtualGasCalculator.java`, `PendingState.java`, `MinerUtils.java`, `BlockToMineBuilder.java`, `BlockExecutor.java`, `TxGasPriceCap.java`, `reference.conf`
- [Fee and gas note (WS3)](ws3-fee-and-gas-model.md), for the uncached read timings and the base fee question
- [Research plan](research-plan.md)

* Stage 1 implementation and tests: `POOL-FINDINGS.md`, branch `pool-spike` (worktree `rskj-pool`, commit `b46a9c77e`)

## Stage 2 input: validation cost on uncached mainnet state (18 November)

Measured on the mainnet node's database at block 9,423,325, opened read-only with the node stopped (`MAINNET-FINDINGS.md`, part B). Medians, at least 200 samples each.

| What a validation would read | Uncached | Cached | Trie nodes | Gas at today's prices |
| --- | --- | --- | --- | --- |
| Code of a Safe proxy and its implementation | 57.5 ms | 73 µs | 43 | 1,600 |
| 1, 4 and 16 storage slots of a Safe | 33, 44 and 82 ms | 41, 41 and 118 µs | 24, 30 and 56 | 200, 800 and 3,200 |
| One `balanceOf` slot (RIF, WRBTC, USD₮0) | 33, 24 and 19 ms | about 30 µs | 30 to 36 | 200 |
| A sponsored sequence: sender, payer, payer code, 4 payer slots | 64 ms | 70 µs | 49 | 2,300 |

What this means for stage 2:

- A realistic contract validation costs about 100 ms uncached (code plus a few slots) for under 3,000 gas. A 100,000 gas cap would allow dozens of times that. The gas cap does not bound the work.
- The count of trie nodes tracks the time far better than gas does: 43 to 56 nodes for 57 to 82 ms. A stage 2 limit should be stated in trie reads.
- The uncached times are specific to this box, whose database sits on a network volume. A node on local disk will be faster. The ratio between cached and uncached, around 800 to 1, is what carries over.
- The gas column maps each read to today's opcode prices. That mapping is the test's choice.

The case for keeping stage 1 free of code execution is stronger with these numbers. "Rootstock can run a looser pool policy than Ethereum" moves from 19% to 14% in the hypothesis log.
