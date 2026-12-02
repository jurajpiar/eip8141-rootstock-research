# Frame transactions on Rootstock: transaction pool policy

*Claude, an AI model, drafted this policy in research sessions directed by Juraj Piar. Its confidence estimates use priors and likelihood ratios that reflect Claude's judgement. The [hypothesis log](hypothesis-log.md) records the updates. The research awaits independent technical review.*

This document proposes rules for admitting frame transactions to a Rootstock node's public transaction pool. A miner can include a transaction that the pool declines if it satisfies the consensus rules in the [draft RSKIP](rskip-frame-transactions.md). The pool policy may become a separate RSKIP. The [mempool and DoS note](ws5-mempool-and-dos-policy.md) gives the measurements and rationale.

## Why a policy is needed

A frame transaction pays only at `APPROVE`. Validation work done before approval is unpaid if approval never comes.

On Rootstock, a gas limit alone gives a poor bound on validation time because a storage read costs the same gas whether or not it hits the cache. On mainnet state, validating a Safe signature took 57.5 ms uncached and 73 µs cached, for the same 1,600 gas.

rskj's pool runs no contract code at admission today. Stage 1 keeps that property.

## Stage 1

Stage 1 is the proposed launch policy. Claude estimates a 72% chance that it is sufficient for launch.

The public pool admits a frame transaction only when all of these hold.

1. **Validation prefix.** The one-frame form starts with a VERIFY frame that targets the sender and approves both execution and payment. The two-frame form starts with a VERIFY frame that targets the sender and approves execution, followed by a VERIFY frame that targets the payer and approves payment. Neither prefix includes a deploy frame, an expiry frame or an atomic flag. No further VERIFY frame may follow the prefix.
2. **No code.** Sender and payer have no code and no delegation.
3. **Signatures.** The secp256k1 signatures verify: the sender's at index 0, and in the two-frame form the payer's at index 1.
4. **Nonce.** The nonce is the sender's next expected nonce, and the sender has no other pending transaction of any type.
5. **Funds.** The payer's balance covers `max_cost` after reservations for its other pending transactions, legacy ones included.
6. **Sponsor cap.** A payer that is not the sender has at most 16 pending sponsored transactions.
7. **Existing limits.** Size up to 128 kB, `max_gas` within the block or sublist limit, and `gas_price` between the minimum gas price and 80 times it.
8. **Quota.** Quota is charged to the payer as well as the sender.
9. **Two-frame form only.** The payer must be a different account from the sender. The payer's VERIFY frame must have at least 700 gas (`FRAME_ENTRY_GAS`) to cover the entry charge. With less gas, that frame halts exceptionally and the transaction is invalid. In the one-frame form, the sender pays for itself. Its VERIFY frame targets the sender, so it incurs no entry charge and this rule sets no minimum for it.

Admission then costs one or two signature checks and one or two account reads.

### Replacement and revalidation

- A replacement must have the same sender and nonce, with both fee fields raised by at least 40%. The payer may change, and the reservation moves with it.
- After each block, the pool revalidates pending frame transactions. It drops a transaction if the sender's nonce has changed or if the sender or payer has gained code.
- If a payer's balance no longer covers its reservations, the pool keeps the highest-priced transactions whose combined reservations fit within that balance and drops the rest.

### What stage 1 leaves out

Stage 1 excludes senders or payers with code (including the EIP's canonical paymaster) and validation prefixes that include deploy or expiry frames. Transactions outside this policy need another route to a miner and must still satisfy the consensus rules.

## Miner rules

- A miner must evict a frame transaction whose validation fails during a block build. rskj today evicts only transactions that throw, so an invalid frame transaction would be executed again for every block template.
- The check that sender and payer still have no code runs before execution, on the mining path used without RSKIP-144 as well.

## Differences from the EIP's mempool rules

| Rule | In the EIP | Here |
| --- | --- | --- |
| Validation | Contract code simulated under trace rules, up to 100,000 gas | No contract code at admission |
| Recognised prefixes | Four | Two |
| Pending per sponsor without code | No limit | 16 |
| Reservation per pending transaction | `max_fee` | `max_cost`, the amount debited at approval. It can be less than or equal to `max_fee`. |
| Replacement bump | 10% | 40%, the node's existing figure |
| Pending per sender | One frame transaction | One transaction of any type |
| Canonical paymaster, expiry frames | Admitted | Not admitted |

## Stage 2

Not designed. It would admit contract validation in the pool under a tracer. The cap must be on trie reads as well as on gas, for the reason given at the top.

## What has been tested

The following results come from the prototype on regtest.

- Tests covered the original versions of rules 1 to 8, replacement and revalidation, and checked the corresponding rejection reasons.
- The prototype implements rule 9 in the two-frame branch. No dedicated test was found that asserts the rejection reason.
- The legacy-transaction parts of rules 4 and 5 were added after testing and are untested.
- Admitting a self-paying frame transaction took 0.93 times as long as a legacy one, and a sponsored one 1.37 times.
- When a sponsor emptied its balance, 16 pending transactions became invalid, as expected.
- One invalid sponsored transaction cost about 270 µs of unpaid work at block building.
- A sender that gained a delegation after admission was dropped from a block build before execution.

Not tested: execution of pending frame transactions for RPC, and gossip between nodes whose quota state differs.

## Open questions

1. Can miners receive transactions outside the public pool? The rsk-core team still needs to confirm the route.
2. Whether 16 is the right sponsor cap. The number is a guess.
3. The limits for stage 2, which need measurement on mainnet state.
4. Whether a stage between 1 and 2 should admit the EIP's canonical paymaster, whose code has not been checked against Rootstock's EVM.
5. Whether this policy should be its own RSKIP.
