# Task: mainnet data for the frame transaction design

Paste this into Claude Code, or tell it: "read TASK-mainnet-data.md and do it". It reuses the method and scripts of `TASK-usage-count.md` (`USAGE-FINDINGS.md`, `timings/usage/`).

**Deadline: the mainnet box `jurajpiar-02` (<mainnet-box>) expires on 20 November 2026 at 08:25 UTC.** Do part A first and write its results before starting part B. If time runs short, stop cleanly and report what was done.

## Why
Several design positions rest on expectations about mainnet that nobody has measured. Predictions are already logged, so report numbers and do not interpret them.

## Guardrails
- Read-only JSON-RPC to the local rskj node through an SSH port-forward, one request at a time, as in the usage count. No transactions, no configuration changes.
- Part A must not start, stop or reconfigure the node. If the node is not running or not synced, stop and report.
- Record `web3_clientVersion` and the output of `systemctl status rsk` (service name and jar only) at the start. This was missed last time.
- Do not read or print `~/install.log`. Do not print environment variables or keys.
- No git push. Results go only to the places listed under "Output".
- Compute every event topic with the node's `web3_sha3`. Do not take hashes or contract addresses from memory. Where a contract address is needed, find it from chain data as described and confirm it by calling the contract.
- Fix the head block at the start and use it for every "at head" query.

## Part A: chain data (read-only RPC)

### M1. Minimum gas price
`eth_getBlockByNumber` returns `minimumGasPrice`. Record the current value, and its distribution over the last 365 days sampled every 1,000th block (minimum, median, maximum, and any step changes with their block numbers). State the value in wei and gwei. From the current value compute: 80 times and 100 times it, and whether 1 gwei, 1.5 gwei, 2 gwei and 1,000 gwei exceed each.

### M2. How far above the minimum transactions pay
Over the last 90 days, sample every 50th block with full transactions. For each transaction compute `gasPrice / block.minimumGasPrice`. Exclude the REMASC transaction and transactions with a zero gas price, and count how many were excluded. Report percentiles (50, 90, 95, 99, max), and the share of transactions above 2, 10, 50 and 80 times the minimum. Report the transaction type field if the node returns one.

### M3. Token holders who cannot pay for a transaction
1. Find the ERC-20 contracts with the most `Transfer(address,address,uint256)` logs in the last 365 days (topic-only `eth_getLogs`, chunked as before; a log with exactly three topics). Take the top 8 by log count. For each call `symbol()`, `name()`, `decimals()` and `totalSupply()` and record the results. Do not assume which is which.
2. For each of the top 8: the set of recipient addresses (topic 2) in the last 365 days. If a set has more than 20,000 addresses, take a seeded random sample of 20,000 and say so.
3. For each address, at the fixed head: `balanceOf`, `eth_getBalance`, and `eth_getCode` length.
4. Report per token, for addresses with no code that still hold at least one whole token: how many there are, and how many have an RBTC balance below the cost of one token transfer. Define that cost as 52,000 gas at the median gas price from M2, and also report the count at 21,000 gas and at the block minimum gas price, so the result does not hang on one threshold. Also report how many hold zero RBTC exactly.
5. Report the same for addresses with code, separately, without interpreting them.
6. For the addresses below the threshold, the distribution of token balance (median, 90th percentile, total) and how many have ever sent a transaction (`eth_getTransactionCount` > 0).

### M4. Approve, then act
1. Count `Approval(address,address,uint256)` logs in the last 90 days (three topics), per month and in total, and the number of distinct owners.
2. Take a seeded random sample of 1,000 of them. For each: the approving transaction's sender, block and nonce; then read the next 10 blocks with full transactions and record whether the same sender has a later transaction (a) to the approved spender, or (b) to any address.
3. Report the share with (a), the share with (b), and the distribution of the block gap. Report how many of the sampled approvals were sent by an address with code or through a contract (transaction `to` not equal to the token).

### M5. Refunds created inside registerBtcTransaction
Using the event definitions in rskj's Bridge code (find the signatures in `BridgeEvents` in the local rskj clone; compute topics with `web3_sha3`), over the whole chain history and separately for the last 365 days, count:
1. `release_requested` logs emitted by the Bridge in transactions whose input calls `registerBtcTransaction` (compare the 4-byte selector, computed from the method signature).
2. The rejected peg-in event or events, by reason if the event carries one.
3. For (1): the distinct transaction senders, and for each sender whether it is a current federation member address (`getFederationAddress` and the federator key methods are available through `eth_call` on the Bridge; say which you used, or say you could not determine membership).
4. For (1): whether the transaction's `to` is the Bridge itself or another contract.

## Part B: validation cost on uncached state (optional, only after part A is written up)
Goal: numbers for the second stage of the mempool policy, which would run account validation code at admission. The earlier disk run (`FEE-FINDINGS-disk.md`, branch `fee-spike-disk`) measured single account reads. This measures what a realistic validation would touch.

Reuse the read-only disk harness and its three protections (kernel read-only mount, read-only database open, in-memory overlay). The node must be stopped for this, as before, and restarted afterwards with `sudo systemctl start rsk`. Record the database size and newest-file time before and after, and confirm the node answers RPC again. If any protection cannot be reproduced exactly, do not run part B.

Measure, each on uncached state and again cached, at least 200 samples each:
1. Loading the code of a deployed Safe proxy and of the implementation it points to (take addresses from `timings/usage/safe_ok.csv`).
2. Reading 1, 2, 4, 8 and 16 distinct storage slots of one such Safe.
3. The same for an ERC-20 `balanceOf` read (one slot) on each of the top 3 tokens from M3.
4. A sequence modelled on a sponsored validation: sender account, payer account, payer code, 4 payer storage slots.
Report median, 90th and 99th percentile time for each, the number of distinct trie nodes read, and the gas those reads cost under today's prices.

## Output
1. `MAINNET-FINDINGS.md` in the root of `EIP-8141-on-rsk/`: one section per measurement, every statement marked run or read, with what did not work.
2. `HANDOFF-mainnet.md`: a short summary.
3. Raw CSVs and scripts under `timings/mainnet/`.
4. Before the box expires, copy off anything from earlier runs that exists only on the box (the raw disk CSVs from the first disk run are known to be there) into `timings/disk-raw/`, and list what was copied.

## Done when
Part A has a result for each of M1 to M5, or an explicit "could not measure, because". Part B is either done with the node restarted and verified, or explicitly not attempted. Then stop.
