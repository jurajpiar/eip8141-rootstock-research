# Task: count existing account-abstraction usage on Rootstock mainnet

Paste this into Claude Code, or tell it: "read TASK-usage-count.md and do it".

## Why
The use-case ranking for frame transactions (WS6) rests on desk research. This task replaces it with counts: how much RIF Relay, ERC-4337 and Safe traffic Rootstock mainnet carries. Predictions were logged before this task was written, so report what you find and do not interpret it.

## Where
The mainnet Boton box `jurajpiar-02` (<mainnet-box>), reached the same way as the disk task. It expires on 20 November 2026 at 08:25 UTC. All queries go to the local rskj node's JSON-RPC on that box (default `http://localhost:4444`).

## Guardrails
- Read-only. JSON-RPC read calls only. No transactions, no node configuration changes, no database writes.
- If the node is not running or not synced, stop and report. Do not start, restart or reconfigure it.
- Do not read or print `~/install.log` (it holds a presigned URL with a session token). Do not print environment variables or keys.
- No git push to any remote. No new branches in `rskj*` worktrees. This task needs no rskj code change.
- Install nothing system-wide. `curl`, `jq` and `python3` standard library are enough. If something else seems necessary, stop and ask.
- Keep the query rate modest (one request at a time, back off on errors). The box is shared with nothing else, but a hung node would cost us the instance.
- Write results only to the two places listed under "Output".

## Step 0: what the node can answer
0. Confirm the node is the stock one. `systemctl status rsk` should show the packaged jar that Boton installed, not a build from our spike branches, and `web3_clientVersion` should report a release version. Record both. The disk task's handoff says the node was restarted on the packaged jar with the database unchanged; verify it. If the node runs anything else, stop and report.
1. `eth_blockNumber`, `eth_syncing`, `net_version` (expect 30). Record the head block and its timestamp. Compare the head timestamp with the wall clock: the node was stopped during the disk runs, so it may still be catching up. If it is more than a few minutes behind, say so and use the head it has.
2. Find the earliest block for which `eth_getLogs` returns data (the node may have been built from a snapshot). Try a known-busy old range and binary search if needed. Record the usable window.
3. Find the block numbers closest to 90 days and 365 days before the head timestamp (binary search on block timestamps).

## Step 1: event topics
Compute topic0 with the node's own `web3_sha3` on the hex-encoded ASCII signature. Do not take hashes from memory or from the web.

| Label | Signature | Source of the signature |
|---|---|---|
| relay_ok | `TransactionRelayed(address,address,bytes32,bytes)` | rsksmart/rif-relay-contracts `IRelayHub.sol` at `ede93f5` |
| relay_reverted | `TransactionRelayedButRevertedByRecipient(address,address,bytes32,bytes)` | same |
| userop | `UserOperationEvent(bytes32,address,address,uint256,bool,uint256,uint256)` | eth-infinitism/account-abstraction `IEntryPoint.sol` |
| safe_ok | `ExecutionSuccess(bytes32,uint256)` | safe-global/safe-smart-account `ISafe.sol` |
| safe_fail | `ExecutionFailure(bytes32,uint256)` | same |

Note: older Safe versions (1.3.0) declare `ExecutionSuccess` without `indexed` on `txHash`. Topic0 is the same; the number of topics differs. Count both forms and report them separately.

## Step 2: collect logs
For each label, call `eth_getLogs` with `topics: [topic0]` and no `address`, in block chunks over the last 365 days (or the whole usable window if that is shorter). Start with chunks of 2,000 blocks and halve on error or timeout. If the 365-day pass finishes in under an hour, extend to the full usable window.

Keep for each log: block number, emitting address, transaction hash, topics, and for `userop` the `success` flag from the data.

## Step 3: aggregate
For each label:
- total in the window, last 365 days, last 90 days, and per calendar month;
- emitting addresses with counts (top 20), and `eth_getCode` length for each of the top 20;
- `relay_*`: distinct relay managers (topic1) and distinct transaction senders (the relay workers);
- `userop`: distinct senders (topic2), share with a non-zero paymaster (topic3), share with `success = false`, and distinct bundlers (the transaction senders, from `eth_getTransactionByHash`, sampled if there are more than 5,000);
- `safe_*`: distinct Safes (emitting addresses).

Also:
- `eth_getCode` at the three standard EntryPoint addresses: `0x5FF137D4b0FDCD49DcA30c7CF57E578a026d2789` (v0.6), `0x0000000071727De22E5E9d8BAf0edAc6f37da032` (v0.7), `0x4337084D9E255Ff0702461CF8895CE9E3b5Ff108` (v0.8). These addresses are from memory: report code length only, and say if any is empty.
- A denominator: estimate total transactions in the last 90 days by sampling `eth_getBlockTransactionCountByNumber` on every 50th block and scaling. Mark it as an estimate.

## Step 4: false positives
A topic-only match also catches unrelated contracts that declare the same event. For each label, say how concentrated the emitters are and flag any top emitter whose code is empty or whose address you cannot tie to the expected system. Do not guess what an unknown contract is.

## Output
1. `USAGE-FINDINGS.md` in the root of `EIP-8141-on-rsk/` (next to the other findings files): node window, topics, one table per label, the denominator, the false-positive notes, and a list of anything that did not work. Numbers only, no conclusions about frame transactions.
2. Raw logs as CSV under `timings/usage/` (one file per label), plus the script used.

## Done when
`USAGE-FINDINGS.md` exists with every table filled or an explicit "could not measure, because". Then stop.
