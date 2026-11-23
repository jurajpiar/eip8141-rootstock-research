# HANDOFF-usage: account-abstraction usage counts on Rootstock mainnet

Self-contained summary for another Claude session. Full tables: `USAGE-FINDINGS.md` (same directory). Raw data and
scripts: `timings/usage/`. Brief: `TASK-usage-count.md`. Numbers only, as the brief asks; no conclusions about frame
transactions.

## Status

- Done. All steps of the brief are complete, plus the user's follow-up:
  1. stop the slow per-label full-history pass;
  2. report the 365-day results;
  3. list older relay event signatures from git history;
  4. re-run full history with one combined `eth_getLogs` per chunk.
- `EIP-8141-on-rsk/` is not a git repository, so nothing was committed. No pushes and no branches. No rskj code
  changes.
- Box `jurajpiar-02` (expires 2026-11-20 08:25 UTC): read-only JSON-RPC through an SSH port-forward, closed at the
  end. Nothing was written on the box, and the node was not touched (running, synced). `install.log` was not read.

## Node and window

- chainId 30, synced. Head fixed at 9,419,977 (2026-11-17 14:35:39 UTC). Logs available from block 615 (full history).
- 90 days back: block 9,165,081. 365 days back: block 8,217,240.
- The node caps `eth_getLogs` at 5,000 blocks.

## Counts

| Label | Last 90 d | Last 365 d | Full history |
|---|---|---|---|
| relay_ok `TransactionRelayed(address,address,bytes32,bytes)` | 3 | 5 | 66 |
| relay_reverted | 0 | 0 | 1 |
| userop `UserOperationEvent` | 1 | 119 | 143 |
| safe_ok `ExecutionSuccess` (1-topic / 2-topic) | 202 (123 / 79) | 1,004 (727 / 277) | 6,485 (6,098 / 387) |
| safe_fail `ExecutionFailure` | 0 | 0 | 55 |
| 14 older relay/GSN signatures from git history | 0 | 0 | 0 |

- **Denominator** (estimate): about 660,900 transactions in the last 90 days (bootstrap 95 % interval 643,200–680,400), from every
  50th block (5,098 samples). The count includes system transactions.
- **Relay:** 3 emitters, each with exactly one manager and one worker.
  - `0x438c…de0bc` is the documented mainnet RelayHub (`rif-relay` `docs/contracts.md` @ `678066d`): 55 ok + 1
    reverted.
  - `0xb3ea…12ad` (8 logs) and `0xb277…fec8` (3 logs, all in the last 90 days) are **not tied** to RIF Relay.
- **ERC-4337:**
  - Emitters are only the v0.6 and v0.7 EntryPoint addresses. v0.8 has code (21,738 B) and no events.
  - 21 senders. 88.8 % of ops have a paymaster, 102 of 143 of them the same paymaster. 1.4 % of ops failed.
  - 7 bundlers, with one sending 114 of 143.
  - Activity peaked Feb–Jun 2026; there was 1 op in the last 90 days.
- **Safe:** 237 Safes in full history and 87 in the last 365 days.
  - Top-emitter singletons resolve to v1.3.0 L2, v1.4.1 L2 and v1.3.0 in `safe-deployments`.
  - Two singletons are **not in** `safe-deployments`: `0xe502…8b40`, used by 18 top emitters including all
    safe_fail, and `0xa042…51ec`, used by 1 emitter.
  - 194 smaller emitters were not checked.

## Method notes and deviations (all disclosed in the findings)

- Topics were computed with the node's `web3_sha3`. In the RIF Relay hub at `ede93f5`, only `relayManager` is indexed,
  so its logs have 2 topics, and all relay logs found have 2 topics.
- **The full-history pass used one `eth_getLogs` per 2,000-block chunk with 19 topic0 values ORed**, split
  locally, on the user's instruction, not one call per label as the brief says. On overlapping ranges it gives
  identical log sets to the per-label passes (last 365 days, all labels; `relay_ok` blocks 615–5.70 M).
- Older signatures: 14 found across every commit and tag of `rif-relay-contracts` (HEAD `ede93f5`) and `rif-relay`
  (HEAD `678066d`, including GSN-era history), with enum `RelayCallStatus` encoded as `uint8`. One of them,
  `TransactionRelayed2`, has a different event name.
- Did not work at first: a single-block earliest-log probe returned null, and was replaced by a range scan. A
  10,000-block probe hit the node's cap.

## Files

- `USAGE-FINDINGS.md`
- `HANDOFF-usage.md`
- `timings/usage/`:
  - `usage_count.py`
  - `relay_sig_history.py`
  - `relay_signatures.json`
  - `safe_singletons.json`
  - `aggregate.json`, `aggregate_full.json`
  - `<label>.csv` (365 days), `<label>_full.csv` (full history, 19 labels)
- Scratch (not results): `/private/tmp/claude-501/-Users-jurajpiar-github-com-jurajpiar-EIP-8141-on-rsk/c650704e-7fd5-4663-bdab-1c955d5c2de1/scratchpad/`
  holds the request caches and the git clones.
