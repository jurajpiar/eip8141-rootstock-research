<!-- Source: https://claude.ai/artifact/4oR2iqMH1BF53Dsh8tSBs2 | exported 2026-11-23 | links to sibling docs point at local files -->

# Existing Rootstock work and use cases for frame transactions (WS9, WS6)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Findings in brief

- Rootstock has proposed sponsored fees and account-defined validation at least five times (RSKIPs 36, 37, 39, 138, 167). All are still drafts. Frame transactions replace them, and RSKIP-545 already replaced 167.
- Frames build directly on three drafts that are implemented in rskj PR #3558: typed envelopes (543), EIP-1559 fields (546) and EIP-7702 delegation (545).
- The use case with the best evidence is paying fees without holding RBTC. RIF Relay does this today through a separate wallet contract per user. Stage 1 of the pool policy serves it with a co-signing sponsor and no contracts.
- Stage 1 is enough to launch, at about 72%. It serves plain EOAs only. Safes, ERC-4337 accounts, RIF Smart Wallets and delegated EOAs wait for stage 2.
- RSKIP-239 (Deferred) measured the same under-pricing of state reads that the WS3 disk run found.
- RSKIP-29, a charge on account creation, was rejected. That is a precedent against the WS3 new-account surcharge.
- Measured on mainnet afterwards: in the last year RIF Relay carried 5 relayed transactions, ERC-4337 carried 119 user operations and Safes executed 1,004 transactions. Existing use of sponsored fees is close to nil.

## Existing proposals

Read from the RSKIPs repository at `09bc60d`. Status is the one written in each file. "Reuse" means frame transactions build on it, "replaced" means frames cover its purpose, "constraint" means the design has to fit around it.

| RSKIP | Status | What it does | Relation to frame transactions |
| --- | --- | --- | --- |
| 543 Typed Transaction Envelope | Draft, implemented in rskj PR #3558 | Adds EIP-2718 style typed transactions | Reuse. A frame transaction is type `0x06` under this envelope. Hard prerequisite. |
| 546 Type 1 and Type 2 formats | Draft, same PR | EIP-1559 fee fields, with the base fee treated as zero | Reuse. The frame fee fields follow it. The base fee reading is the open WS3 question. |
| 545 Set Code for EOAs | Draft, same PR | EIP-7702 delegation | Reuse and overlap. EIP-8141 requires it. On its own it already gives batching and sponsorship to an EOA that delegates to wallet code. Its pool rule (one pending transaction per delegated account) matches the frame rule. |
| 167 Install Code Precompile | Draft | Lets an EOA install code so it can act as a smart wallet for token-paid meta-transactions | Replaced, first by 545 (which cites it), then by frames. It bans `CREATE` and RBTC transfers inside the EOA to protect pool invariants. That is the problem the frame payer reservation solves. |
| 138 Multi-signed transactions | Draft | Several signers per transaction, one of whom pays the gas ("enveloping") | Replaced. A payer frame plus VERIFY frames covers it. Its parallel nonce queues have no equivalent in EIP-8141. |
| 36 Transaction Encapsulation | Draft | Fees paid in another currency | Replaced by a sponsor frame plus a token transfer frame. |
| 37 Single Address Smart Wallets | Draft | Account-defined signature check code (`SigVerCode`) | Replaced. A VERIFY frame is the same idea. |
| 39 Multi-key Accounts | Draft | A list of keys per account | Replaced by account code in a VERIFY frame. |
| 212, 213 Transaction versioning | Draft | Earlier format versioning | Replaced by 543. |
| 10 Transactions never invalidate blocks | Accepted, not in rskj | An invalid transaction is skipped and the block stays valid | Would soften one frame risk (a frame transaction that stops validating between pool and block). rskj still interrupts block execution on an invalid transaction (`BlockExecutor`), so builders must be exact. |
| 29 Account creation cost | Rejected | Raises the cost of creating accounts to deter state spam | Precedent against the 14,000 new-account surcharge proposed in WS3. The file does not record why it was rejected. |
| 239 Reprice Trie Read Opcodes | Deferred | `SLOAD` 200 to 800, `BALANCE` and `EXTCODEHASH` 400 to 700 | Corroborates the WS3 disk finding. It puts the real cost of an `SLOAD` between 1,000 and 83,000 gas depending on caching. A frame entry priced at 700 inherits the same under-pricing of uncached reads. |
| 240 Storage Rent, 244 Variable Storage Costs | Deferred, Draft | Rootstock's own answers to state growth | Alternative to the EIP's separate state gas (EIP-8037). WS3 keeps one gas pool, so neither is needed for launch. |
| 252 Gas Price Cap | Adopted | A block is invalid if a transaction's gas price exceeds 100 times the block's minimum. The pool rejects above 80 times. | Constraint. Applied to frame transactions in the WS5 stage 1 rules. |
| 09 Minimum Gas Price, 412 BASEFEE | Adopted | Miners negotiate a minimum gas price. `BASEFEE` returns it | Constraint. Source of the base fee question. |
| 15, 85 REMASC | Adopted | Fees are pooled and split among miners over later blocks | Reuse unchanged. REMASC receives the fee whoever the payer is. The spike confirmed the payer split works. |
| 144 Parallel Transaction Execution | Adopted on testnet | Transactions placed in parallel sublists by the state they touch | Constraint, already examined in the research plan by code reading. The miner executes first and assigns sublists from the keys it observed, so a late-bound payer does not break correctness (9% that it does). Sponsored transactions sharing a payer lose parallelism (89%). Mainnet does not run it. |
| 11, 191 TXINDEX | Adopted | 191 disabled the `TXINDEX` opcode at Iris | Frees opcode `0xaa` for `APPROVE`. |
| 185 Peg-out refund and events | Adopted | Bridge rejects peg-outs whose caller is a contract | Constraint for WS8. What a frame sender with code counts as is undecided. |
| 558 Blob Carrying Transactions | Draft | EIP-4844 | Frame transactions carry blob hashes. WS3 makes them invalid until this lands. |

No RSKIP proposes a P256 verification precompile. P256 frame signatures stay invalid until one does.

## Existing systems in use

### RIF Relay

RIF Relay lets a user pay fees in an ERC-20 token, or have a sponsor pay them. It started as a fork of the Gas Station Network and is at version 1. Each user acts through a Smart Wallet contract owned by their EOA, deployed with `CREATE2` on first use. A Relay Server signs an envelope with a Relay Worker key and calls the Relay Hub. The hub checks the worker's stake and a Relay Verifier checks the token, and then the Smart Wallet checks the user's signature, pays the token fee and calls the destination.

| RIF Relay part | Frame transaction equivalent |
| --- | --- |
| Smart Wallet (separate address from the user's EOA) | The sender itself. In stage 1 the user's plain EOA is the sender, so the destination sees the EOA. |
| User signature and nonce check in the wallet | VERIFY frame on the sender, using default code |
| Relay Worker paying RBTC | Payer approved in a VERIFY frame. In stage 1 the payer is a plain sponsor account that co-signs. |
| Token payment inside the wallet call | A SENDER frame that transfers the token to the sponsor |
| Relay Verifier (accepted tokens, balance) | Checked off-chain by the sponsor before it co-signs |
| Relay Hub, Stake Manager | Not needed. The transaction goes to the public pool. |
| Relay Server | Still needed in stage 1 as the service that co-signs. It no longer submits. |

The docs give an average overhead of 97,695 gas for the version 0.2 Smart Wallet (172,400 in version 0.1, version 1 "TBD"). The page is unclear on whether that figure is relay overhead or deployment. Under the WS3 proposal a sponsored frame transaction adds one signature (3,000), one frame (475) and one frame entry (700) over a self-paid one, plus calldata.

Existing RIF Relay users hold their tokens at Smart Wallet addresses. Those wallets cannot be frame senders in stage 1, because they have code. The docs say wallet logic is fixed at deployment, so they probably cannot be taught `APPROVE` later either. Users would have to move assets to the EOA.

Claude found no usage figures and no list of integrators. The docs do not say whether the project is maintained.

### ERC-4337 and smart accounts

The developer portal lists Etherspot Prime SDK as supported on mainnet and testnet, with the Skandha bundler and the Arka paymaster. Safe multisig is available on Rootstock, and RIF Multisig is built on the Safe contracts. Claude found no EntryPoint address, bundler endpoint or usage number in the pages it read.

ERC-4337 accounts and Safes are contracts. As frame senders they need stage 2 of the pool policy, or a direct route to a miner.

## Use cases ranked

Ranked by evidence of demand on Rootstock first, then by what frames add over what exists. The evidence is thin everywhere: Claude found no usage numbers for any existing system, so the ranking rests on what people chose to build and propose.

| Rank | Use case | Evidence of demand on Rootstock | Served today by | Pool stage |
| --- | --- | --- | --- | --- |
| 1 | Fees paid by a sponsor or in a token, for a plain EOA | Strongest. RIF Relay exists for this and has had three versions. RSKIPs 36, 138, 167 and 545 all give it as motivation. | RIF Relay, with a separate wallet address and about 97,695 gas overhead. Etherspot Arka. | Stage 1, with a sponsor account that co-signs (16 pending per sponsor key) |
| 2 | Atomic batching for a plain EOA | Indirect. RSKIP-545 lists it. The WS3 measurement shows the saving: ten transfers cost 88,265 gas in one frame transaction against 210,000 as ten legacy ones. | Nothing on mainnet. RSKIP-545 would, for EOAs that delegate. | Stage 1 |
| 3 | Contract accounts as senders (Safe, ERC-4337 accounts, RIF Smart Wallets, delegated EOAs) | Moderate. Safe and RIF Multisig are deployed. No numbers. | An EOA or bundler submits on the account's behalf | Stage 2, or direct to a miner |
| 4 | Key rotation and other signature schemes (passkeys, post-quantum) | Weak. RSKIPs 37 and 39 are old drafts. This is the EIP's lead motivation on Ethereum, and Claude found no Rootstock request for it. | Contract wallets only | Stage 2. P256 also needs a precompile. |
| 5 | Sponsorship at scale through the canonical paymaster | None found | Nothing | Not in stage 1 as written. Could be added without running arbitrary code (see below). |

This ranking was written before any usage data. The count below weakens rank 1: the systems built for sponsored fees are barely used, and the only steady activity is Safe multisigs (rank 3). Claude has left the order as written, because low use of an awkward system says little about demand for a native one. Claude's confidence that there is material demand for sponsored fees today is 49%, against the 70% the ranking implied.

### On-chain usage count, 17 November

Counted by event signature on a mainnet node at head 9,419,977 (`USAGE-FINDINGS.md`). The node holds full history. That it runs the stock release rests on the disk task's handoff, and this run did not check it.

| System | Last 365 days | Last 90 days | Notes |
| --- | --- | --- | --- |
| RIF Relay relayed transactions | 5 | 3 | 2 on the documented version 1 Relay Hub, 3 on a contract that could not be tied to RIF Relay |
| ERC-4337 user operations | 119 | 1 | 15 senders, 3 bundlers. 107 sponsored, 102 by one paymaster. Almost all between February and July 2026. |
| Safe executions | 1,004 | 202 | 87 Safes, steady through the year. The implementation behind them is not yet verified. |
| All transactions | not estimated | about 660,900, of which about 402,000 are ordinary transactions. The rest are REMASC's one transaction per block. | Sampled every 50th block |

EntryPoint versions 0.6, 0.7 and 0.8 all have code on mainnet. Over the chain's whole history: RIF Relay emitted 67 relay events, the first in January 2023, never more than 20 in a month. ERC-4337 carried 143 user operations. Safes executed 6,485 transactions from 237 Safes since August 2020, with a peak of 2,930 in 2025. None of 14 older RIF Relay event signatures found in the repository history appears on chain.

Three readings, in order of how well the data supports them:

- Almost nobody is left out by stage 1 today. Contract-account traffic is about 0.05% of ordinary transactions. (An earlier version said 0.03%, against a total that wrongly included one REMASC transaction per block.)
- Among the few ERC-4337 users, sponsorship is the normal case (90% of operations). That is one project's activity, so it is a weak signal.
- The data cannot separate "no demand for sponsored fees" from "demand that RIF Relay's design did not capture". Full history shows RIF Relay never had real traffic, which lowered Claude's confidence in present demand to 39%. The holder data below then raised it to 49%.

### Mainnet data, 18 November

Measured on the same node at head 9,422,825 (`MAINNET-FINDINGS.md`). The node runs RskJ 9.1.0 from the packaged jar.

**Scale of the chain.** In 90 days there were about 402,000 transactions other than the one REMASC transaction per block. About 14% of those are federation calls to the Bridge. Every sampled transaction is type 0.

**Token holders who cannot pay.** For each of the eight most-transferred tokens, every address that received it in the last year was checked. The table counts addresses with no code that still hold at least one whole token.

| Token | Holders | Cannot pay for one token transfer | Share | Hold no RBTC at all |
| --- | --- | --- | --- | --- |
| RIF | 662 | 317 | 48% | 307 |
| USD₮0 | 238 | 95 | 40% | 91 |
| USDT | 90 | 21 | 23% | 18 |
| USDRIF | 310 | 61 | 20% | 38 |
| DOC | 341 | 47 | 14% | 35 |
| XUSD | 56 | 8 | 14% | 4 |
| rUSDT | 69 | 6 | 9% | 3 |

WRBTC has one such holder, who can pay. The threshold is 52,000 gas at the median gas price, and other thresholds move the counts by a few addresses.

Two readings of this, and both hold:

- **The share is high.** Two in five recent holders of the most-used stablecoin cannot move it. This is the first direct evidence of a need for sponsored or token-paid fees that does not depend on anyone adopting RIF Relay.
- **The absolute need is small.** The 95 stranded USD₮0 addresses hold about 4,535 dollars in total, with a median of 12. Only 7 of them have ever sent a transaction. Some will be deposit addresses, abandoned bridge arrivals or dust. Only 6,250 addresses received any of these tokens in a year.

**Approve, then act.** There were 23,634 token approvals in 90 days, from 1,057 owners. In a sample of 1,000, only 153 were approve transactions sent directly to the token, and 93 of those (61%) were followed within 10 blocks by a transaction from the same sender to the approved spender. Scaled up, that is roughly 2,200 approve-then-act pairs in 90 days, or about 0.6% of ordinary transactions. So batching would remove well under 1% of today's transactions. Claude had expected the pattern to be more common.

**What this does to the ranking.** Sponsored fees keep first place, now on measured need and no longer on the existence of RIF Relay. Batching (rank 2) has weaker support than Claude assumed: its gas saving is real, but the pattern it serves is rare on Rootstock today.

## What this means for the design

**Stage 1 of the pool policy is enough to launch: about 70%.** Claude started at 50%. The two use cases with the best evidence both work in stage 1, which favours launching on it (likelihood ratio about 3). Two things count against (about 0.7 together). RSKIP-545 alone delivers batching and sponsorship to delegated EOAs, so the stage 1 gain is for accounts with no code. Every existing smart-wallet user is outside stage 1. Odds of 1 times 3 times 0.7 give roughly 68%. Evidence that would move it: sponsor volumes above what 16 pending per key supports, a wallet team that needs contract senders at launch, or rsk-core saying miners have no direct route for transactions outside the public pool.

Consequences for the other workstreams:

1. **Stage 1 and RSKIP-545 exclude each other per account.** Rule 2 rejects a sender with a delegation. If both ship in the same upgrade, a user who delegates loses public-pool frame transactions until stage 2. The RSKIP has to say this plainly.
2. **A stage 1b is available.** The EIP lets a node admit the canonical paymaster by code match and evaluate it directly, with no arbitrary code run. It still needs an off-chain signer, but its funds cannot leave without a delay, so the cap of 16 is unnecessary for it. Worth building only if sponsors need the volume.
3. **RIF Relay does not migrate by itself.** Its contracts keep working as ordinary transactions. A Relay Server can become a stage 1 sponsor that co-signs, and users would move assets from their Smart Wallet to their EOA. This needs the RIF Relay owners' view.
4. **The new-account surcharge needs the RSKIP-29 history.** A similar charge was rejected once. The reason should be known before the surcharge goes into a draft. Claude's 65% on the surcharge drops to about 55% until then.
5. **Cite RSKIP-239 in the note to rsk-core.** The under-pricing of uncached reads was measured and proposed for repricing before, then deferred. The WS3 disk numbers are new evidence for reopening it.
6. **WS8 gains a question from RSKIP-185:** whether a frame sender that has code is a "contract caller" for peg-outs.
7. **RSKIP-144 costs sponsored transactions their parallelism.** This is already in the plan's hypotheses at 89%, from code reading. It still has to be measured on the prototype.

## Open questions

| Question | Who can answer |
| --- | --- |
| How many relayed transactions does RIF Relay carry, and who integrates it? | RIF Relay owners |
| Is RIF Relay maintained, and would its server become a frame sponsor? | RIF Relay owners |
| Is there ERC-4337 traffic on Rootstock mainnet (EntryPoint address, bundler)? | Etherspot or the developer relations team. An on-chain count is possible once the address is known. |
| Why was RSKIP-29 rejected? | Sergio, its author (2017) |
| Why was RSKIP-239 (by Sergio and Shreemoy, 2021) deferred, and would new measurements reopen it? | rsk-core |
| Do sponsors need more than 16 pending transactions per key? | Whoever would run a sponsor |
| Will RSKIP-545 and frame transactions activate together? | rsk-core |
| Does any wallet team need contract senders at launch? | Wallet teams |

## Sources

- RSKIPs repository, master `09bc60d`: RSKIPs 09, 10, 11, 15, 29, 36, 37, 39, 85, 138, 144, 167, 185, 191, 212, 213, 239, 240, 244, 252, 412, 543, 545, 546, 558
- rskj PR #3558 head `49db5f1`: `BlockExecutor.java`, `BridgeSupport.java`
- EIP-8141 at `dc5d5fa`, Mempool section
- [RIF Relay architecture](https://dev.rootstock.io/developers/integrate/rif-relay/architecture/), [introduction](https://dev.rootstock.io/rif/relay/intro/), [gas costs](https://dev.rootstock.io/developers/integrate/rif-relay/gas-costs/), [versions](https://dev.rootstock.io/developers/integrate/rif-relay/versions/) (pages dated 7 Sep 2026)
- [Account abstraction tools on Rootstock](https://dev.rootstock.io/dev-tools/account-abstraction/), [Etherspot](https://dev.rootstock.io/dev-tools/account-abstraction/etherspot/)
- [Safe multisig on Rootstock](https://rootstock.io/blog/safe-multisig-wallet-now-available-on-rootstock/) (title only, not read), [RIF Multisig](https://dev.rootstock.io/rif/multisig/) (search result only)
- WS3 and WS5 notes in this project for the gas figures and the stage 1 rules
