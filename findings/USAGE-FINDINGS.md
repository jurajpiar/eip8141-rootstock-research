# USAGE-FINDINGS: account-abstraction usage on Rootstock mainnet (counts)

Counts of RIF Relay, ERC-4337 and Safe events on Rootstock mainnet, from the local rskj node's JSON-RPC on
`jurajpiar-02`. Numbers only; no conclusions about frame transactions. Raw logs, aggregates and scripts are in
`timings/usage/`. Measured 2026-11-17.

Read-only throughout: JSON-RPC read calls only (`eth_blockNumber`, `eth_syncing`, `net_version`, `web3_sha3`,
`eth_getBlockByNumber`, `eth_getLogs`, `eth_getCode`, `eth_getTransactionByHash`,
`eth_getBlockTransactionCountByNumber`), one request at a time, sent through an SSH port-forward from the
workstation. Nothing was written on the box. The node was not started, stopped or reconfigured.

## Step 0: node and window

| Item | Value |
|---|---|
| `net_version` | 30 |
| `eth_syncing` | false |
| Head block (fixed for this run) | 9,419,977, timestamp 1794926139 = 2026-11-17 14:35:39 UTC (wall clock 56 s later) |
| Earliest block with `eth_getLogs` data | 615 (first log on the chain found by scanning 1,000-block ranges from genesis; the node holds full history) |
| `eth_getLogs` probes (logs in 1,000 blocks, no filter) | from 1: 10; 100,000: 17,046; 1,000,000: 701; 3,000,000: 6,714; 6,000,000: 4,610; 9,000,000: 5,462 |
| Block nearest to head − 90 days | 9,165,081 (2026-08-19 14:36:40 UTC) |
| Block nearest to head − 365 days | 8,217,240 (2025-11-17 14:36:06 UTC) |
| Node limit found | `eth_getLogs` rejects ranges over 5,000 blocks (`-32012 Cannot query more than 5000 blocks at once`) |

"Nearest" = first block with timestamp ≥ the target (binary search on block timestamps).

## Step 1: event topics (computed with the node's `web3_sha3`)

| Label | Signature | topic0 |
|---|---|---|
| relay_ok | `TransactionRelayed(address,address,bytes32,bytes)` | `0xdf198d2c3963f45c88b865617cc67ce19c4857c2e764157f09d482bebc7d2694` |
| relay_reverted | `TransactionRelayedButRevertedByRecipient(address,address,bytes32,bytes)` | `0x1b6a6ede6c95fbbcfcda7be07a07972d087a6bcd66b05a460c44408b580c649b` |
| userop | `UserOperationEvent(bytes32,address,address,uint256,bool,uint256,uint256)` | `0x49628fd1471006c1482da88028e9ce4dbb080b815c9b0344d39e5a8e6ec1419f` |
| safe_ok | `ExecutionSuccess(bytes32,uint256)` | `0x442e715f626346e8c54381002da614f62bee8d27386535b2521ec8540898556e` |
| safe_fail | `ExecutionFailure(bytes32,uint256)` | `0x23428b18acfb3ea64b08dc0c1d296ea9c09702c09083ca5272e64d115b687d23` |

In `rif-relay-contracts` at `ede93f5`, both relay events index only `relayManager`, so a matching RelayHub log
has 2 topics. Every relay log found has 2 topics.

## Step 2: collection (last 365 days)

`eth_getLogs` with `topics: [topic0]`, no address, one label at a time, 2,000-block chunks over blocks
8,217,240–9,419,977. It took 1,091 s for 3,010 calls, with 0 errors and no chunk halving.

## Step 3: results, last 365 days

### Totals

| Label | Last 365 d | Last 90 d | Emitting addresses |
|---|---|---|---|
| relay_ok | 5 | 3 | 2 |
| relay_reverted | 0 | 0 | 0 |
| userop | 119 | 1 | 2 |
| safe_ok (all) | 1,004 | 202 | 87 |
| safe_ok, 1 topic (`txHash` not indexed, 1.3.0 form) | 727 | 123 | 50 |
| safe_ok, 2 topics (`txHash` indexed) | 277 | 79 | 41 |
| safe_fail (both forms) | 0 | 0 | 0 |

4 Safes emitted both forms in the window (50 + 41 − 4 = 87).

### Per calendar month (UTC; 2025-11 starts at 17 Nov, 2026-11 ends at 17 Nov)

| Month | relay_ok | relay_reverted | userop | safe_ok 1-topic | safe_ok 2-topic | safe_fail 1-topic | safe_fail 2-topic |
|---|---|---|---|---|---|---|---|
| 2025-11 | 0 | 0 | 0 | 51 | 16 | 0 | 0 |
| 2025-12 | 0 | 0 | 0 | 53 | 28 | 0 | 0 |
| 2026-01 | 0 | 0 | 0 | 65 | 14 | 0 | 0 |
| 2026-02 | 0 | 0 | 18 | 40 | 17 | 0 | 0 |
| 2026-03 | 0 | 0 | 27 | 52 | 29 | 0 | 0 |
| 2026-04 | 0 | 0 | 50 | 58 | 27 | 0 | 0 |
| 2026-05 | 0 | 0 | 15 | 95 | 24 | 0 | 0 |
| 2026-06 | 0 | 0 | 6 | 78 | 16 | 0 | 0 |
| 2026-07 | 2 | 0 | 2 | 75 | 17 | 0 | 0 |
| 2026-08 | 0 | 0 | 0 | 56 | 11 | 0 | 0 |
| 2026-09 | 0 | 0 | 0 | 37 | 52 | 0 | 0 |
| 2026-10 | 0 | 0 | 0 | 48 | 18 | 0 | 0 |
| 2026-11 | 3 | 0 | 1 | 19 | 8 | 0 | 0 |

### relay_ok / relay_reverted

| Emitter | Logs | Code length (B) | relayManager (topic1) | Tx sender (relay worker) |
|---|---|---|---|---|
| `0xb277ef52c98e72e1f9afd4b36201d0b56368fec8` | 3 (blocks 9,387,646; 9,409,964; 9,419,937) | 9,719 | `0x0b27c3b1536cf0e9783ebeba2912c9480789ec9f` | `0x28214e75c4e9b154ff5b0e99856c874aea7541a1` |
| `0x438ce7f1fec910588be0fa0facd27d82de1de0bc` | 2 (blocks 9,054,706; 9,054,708) | 9,335 | `0xb2f45bc8a542cc04abb1df145bfdb0a2909109be` | `0xc67658a67c874ec7d442a545845cd37a666a3e9a` |

- Distinct relay managers (topic1): 2. Distinct transaction senders: 2, from all 5 transactions, not sampled.
- In all 5 logs, the `relayWorker` field (data word 0) equals the transaction sender.
- relay_reverted: no logs, so no table.

### userop

| Emitter | Logs | success = false | Code length (B) |
|---|---|---|---|
| `0x5ff137d4b0fdcd49dca30c7cf57e578a026d2789` | 110 | 2 | 23,689 |
| `0x0000000071727de22e5e9d8baf0edac6f37da032` | 9 | 0 | 16,035 |

- Distinct senders (topic2): 15. The top five hold 33, 26, 15, 12 and 10 ops.
- Non-zero paymaster (topic3): 107 of 119 (89.9 %). By paymaster:

  | Paymaster | Ops |
  |---|---|
  | `0x51672b4e50c2c87d834df13138a88660ab6c4e0b` | 102 |
  | zero | 12 |
  | `0x6172442f098b302fc0c0c699f6fa1b26bc3ee32c` | 4 |
  | `0x734bde8b89ad531e5bbf92138c2f6022d42cb648` | 1 |

- success = false: 2 of 119 (1.7 %).
- Distinct bundlers (transaction senders): 3, from all 119 transactions, not sampled:

  | Bundler | Transactions |
  |---|---|
  | `0xdcdd0ddeaa0407c26dfcd481de9a34e1c55f8d54` | 110 |
  | `0xb1bcca2ac714a6eed7742866a2ec772394e9ea1a` | 8 |
  | `0x7fd038e0b26a0a6943656baf228bccbc1ce6c830` | 1 |

### safe_ok / safe_fail

- Distinct Safes (emitting addresses): 87. 50 emit the 1-topic form and 41 the 2-topic form.
- The top emitter holds 11.5 % of logs and the top three 22.9 %.
- All 20 top emitters have 171-byte code.

| Emitter | Logs | Code (B) |
|---|---|---|
| `0x525a134b58612571d33a57046f91d7eafb52fb5b` | 115 | 171 |
| `0x7919a33e21a79edcb54fec8cf1a68546bb97265a` | 62 | 171 |
| `0x538db8bdd683b941d6cee61d9a7a128d53c32522` | 53 | 171 |
| `0x425d1d17c33bdc0615ea18d1b18cca7e14beeb58` | 49 | 171 |
| `0x267a6073637408b6a1d34d685ff5720a0cbcbd9d` | 49 | 171 |
| `0x5424a7ab788af9ec60e29efc7abac7c0a7f722ab` | 43 | 171 |
| `0x520c75a3ac952aa6b846ff1eedff983c125d1fcd` | 43 | 171 |
| `0x532bfc318975c540a663f7769bee74d9bf322b55` | 35 | 171 |
| `0x790076ada27c0fc6ae9baf17ec4b08c027dcd0fd` | 34 | 171 |
| `0xe5e180156ecd41a04ae9aa60f8fb6187b92e95f2` | 32 | 171 |
| `0xeb911914097339ac513af1cc19e7cdb875832e75` | 32 | 171 |
| `0x21937f39e592e81a6a6f09482f419a22ef6ea60a` | 29 | 171 |
| `0xd9db26176dd2a905aaf9213581366a5bb3913573` | 24 | 171 |
| `0xdd8e07a57560ada0a2d84a96c457a5e6ddd488b7` | 24 | 171 |
| `0xb391bf129c19dbeb87341f5c1fdef280e23918db` | 23 | 171 |
| `0x48229e5d82a186aa89a99212d2d59f5674aa5b6c` | 21 | 171 |
| `0x55e2f905d91589156c58d74fb3da3ed8f4d1c1af` | 20 | 171 |
| `0xb5b554a91a4813a1f05327530f5a4bbca6faa633` | 17 | 171 |
| `0xdd15cce91659854d953ebf0fd7ab970d7ed6bce6` | 17 | 171 |
| `0x0fe062194eaf4ff7d33a4b69f20604c2bb7671d2` | 16 | 171 |

safe_fail: no logs in either form.

### Standard EntryPoint addresses (addresses from memory, as the brief says)

| Version | Address | Code length (B) |
|---|---|---|
| v0.6 | `0x5FF137D4b0FDCD49DcA30c7CF57E578a026d2789` | 23,689 |
| v0.7 | `0x0000000071727De22E5E9d8BAf0edAc6f37da032` | 16,035 |
| v0.8 | `0x4337084D9E255Ff0702461CF8895CE9E3b5Ff108` | 21,738 |

None is empty. v0.8 emitted no `UserOperationEvent` in the window.

### Denominator: transactions in the last 90 days (estimate)

| Item | Value |
|---|---|
| Blocks in window | 254,897 (9,165,081–9,419,977) |
| Blocks sampled | 5,098 (every 50th, `eth_getBlockTransactionCountByNumber`) |
| Mean transactions per sampled block | 2.593 |
| Sampled blocks with 0 transactions | 0 |
| **Estimated total transactions** | **≈ 660,900** (bootstrap 95 % interval 643,200–680,400) |

This is an estimate: a systematic sample scaled to the whole window. The count is every transaction the node
reports per block, including system transactions. I did not separate those out.

## Step 4: false positives (last 365 days)

- **relay_ok:** 2 emitters, so the counts are fully concentrated.
  - `0x438ce7f1…de0bc` is listed as the mainnet **RelayHub** (RIF Relay v1) in `rsksmart/rif-relay` `docs/contracts.md`
    at commit `678066d`.
  - `0xb277ef52…fec8` (9,719 B of code) appears nowhere in either repo's history, so **I cannot tie it to RIF Relay**. Its logs
    have the RelayHub shape (2 topics; `relayWorker` = transaction sender), but that does not identify it.
- **userop:** 2 emitters, both at the standard v0.6 and v0.7 EntryPoint addresses (addresses from memory, as above), both
  with code. All 119 logs have 4 topics, as the interface declares.
- **safe_ok:** spread over 87 emitters; the top one has 11.5 %.
  - All top 20 have identical 171-byte code. I have not checked which implementation (singleton) each one delegates
    to, so these are not tied to Safe beyond the event signature and identical small code.
  - I ran that check (`eth_getStorageAt` slot 0) after the full-history pass. All 20 of these emitters point to a singleton listed
    in `safe-global/safe-deployments`: 13 to v1.3.0 `gnosis_safe_l2`, 6 to v1.4.1 `safe_l2`, 1 to v1.3.0 `gnosis_safe`. See
    the full-history section.
- **relay_reverted, safe_fail:** no logs, so nothing to assess.
- **Empty code among top emitters:** none, for any label.

## What did not work or was changed

1. My first earliest-log probe checked single blocks (0, 1, 2, 10, 100, 1,000), found nothing and returned null. I
   replaced it with a scan of 1,000-block ranges from genesis, which found block 615.
2. My first range probe used 10,000 blocks and was rejected by the node's 5,000-block cap. I reduced it to 1,000.
   Collection chunks (2,000) were within the cap.
3. The brief's full-window extension, one label at a time, was started after the 365-day pass (1,091 s, under an hour).
   It ran at about 1.45 s per call on old blocks, about 7.5 h projected. It was stopped on instruction at block about
   5.70 M, in `relay_ok` only. It found 29 `relay_ok` logs in blocks 615–5,700,614. The combined pass found the
   same 29 (same transaction hash and log index). They are reported in the full-history section.
4. Safe singleton check: run after the full-history pass (see that section).

## Older relay signatures (git history)

I searched every commit (265 and 1,642) and every tag (31 and 6) of clones of `rsksmart/rif-relay-contracts` (HEAD
`ede93f5`) and `rsksmart/rif-relay` (HEAD `678066d`) for `event TransactionRelayed*` declarations. The ABI type of the
enum `RelayCallStatus` is `uint8`. `rif-relay`'s history includes early GSN-era commits (2018–2020).

Script: `timings/usage/relay_sig_history.py`. Full list with every commit: `timings/usage/relay_signatures.json`.

| Label | Signature | Commits | First (date, repo, commit) | Last | Tags containing it | topic0 (`web3_sha3`) |
|---|---|---|---|---|---|---|
| relay_ok | `TransactionRelayed(address,address,bytes32,bytes)` | 666 | 2021-02-08 rif-relay `2f82a16d9` | 2026-10-22 rif-relay-contracts `ede93f511` | 34 (rif-relay-contracts tags from `0.0.1-alpha`) | `0xdf198d2c…2694` |
| relay_reverted | `TransactionRelayedButRevertedByRecipient(address,address,bytes32,bytes)` | 666 | 2021-02-08 rif-relay `2f82a16d9` | 2026-10-22 rif-relay-contracts `ede93f511` | 34 | `0x1b6a6ede…649b` |
| relay_old_01 | `TransactionRelayed(address,address,address,address,address,bytes4,uint8,bytes,uint256)` | 23 | 2020-07-20 rif-relay `0ca6aaee2` | 2020-07-28 rif-relay `462d547b2` | none | `0x7346d73c3bec165e105c5136ee2ccb975ff8ae6ca3f3cf5e852c3091a6960cb9` |
| relay_old_02 | `TransactionRelayed(address,address,address,address,address,bytes4,uint8,uint256)` | 705 | 2020-04-02 rif-relay `c2ad9dedd` | 2024-07-08 rif-relay `fa28abbb3` | rif-relay@v1.0, rif-relay@v1.0.1 | `0xc9aa709786a3d5fe2cc947abc1ba8cbb0f6decb57aa74b84eb7f558125fee454` |
| relay_old_03 | `TransactionRelayed(address,address,address,address,bytes4,uint256)` | 10 | 2020-12-19 rif-relay `c4523145c` | 2021-02-02 rif-relay `6aeb8add7` | none | `0x6d5c4c5a88a81987a01df93d6ef1ca4743e3ff1583f4e675060f74f8e47b70f5` |
| relay_old_04 | `TransactionRelayed(address,address,address,address,bytes4,uint8,uint256)` | 46 | 2020-02-06 rif-relay `f190cded1` | 2021-02-02 rif-relay `ace02841e` | none | `0x5e7d35df5a8557c3d0a3b17dff9b116cec974e0608e09dd817217cf1dc69940b` |
| relay_old_05 | `TransactionRelayed(address,address,address,bytes32,bool,uint256)` | 79 | 2019-01-17 rif-relay `db9e503fb` | 2019-05-05 rif-relay `e828ddfba` | none | `0xf54533f66ea195d23acad815f90dba0e665cae15c21343db0cc8cb66744ef231` |
| relay_old_06 | `TransactionRelayed(address,address,address,bytes32,uint256,uint256)` | 7 | 2019-05-05 rif-relay `04ae68ec0` | 2019-05-21 rif-relay `4d55b6917` | none | `0xad01456c8e9f959e0f8d54ed1b3f64fa2de083d3c8c6eaaee3069e241e3c1b8f` |
| relay_old_07 | `TransactionRelayed(address,address,address,bytes4,uint256,uint256)` | 58 | 2019-05-23 rif-relay `612bee7da` | 2019-07-12 rif-relay `f12756fe0` | none | `0x6bce751b77baae776bc8aeb6e93c70e8f5c6b829dcffde8c0de5cb96c82f2641` |
| relay_old_08 | `TransactionRelayed(address,address,address,bytes4,uint8,uint256)` | 90 | 2019-07-02 rif-relay `4d943b2b0` | 2020-08-06 rif-relay `7d05de438` | none | `0xab74390d395916d9e0006298d47938a5def5d367054dcca78fa6ec84381f3f22` |
| relay_old_09 | `TransactionRelayed(address,address,bytes32)` | 43 | 2021-01-25 rif-relay `d8e4d15ff` | 2021-02-06 rif-relay `18aba8a59` | none | `0x0ea2575260847f716d7967738acc842de4abccbd42713c592f95cd80a65d06dc` |
| relay_old_10 | `TransactionRelayed(address,address,bytes32,bool,uint256)` | 5 | 2019-01-09 rif-relay `696ae64a5` | 2019-01-16 rif-relay `d8be01f4c` | none | `0x75331dafe4e699a4c54d62ab17499fa8a2373412a386c964a6969af1619a7da5` |
| relay_old_11 | `TransactionRelayed(address,bytes32,address,bool,uint256)` | 73 | 2018-12-10 rif-relay `1614104f2` | 2019-01-09 rif-relay `e55d958b0` | none | `0xdf693995c4a593e32e0e13a264d0dede977dcc1eaeb88a9ec066711c1e1b6db3` |
| relay_old_12 | `TransactionRelayed2(address,address,bytes32)` (different event name) | 10 | 2020-12-19 rif-relay `c4523145c` | 2021-02-02 rif-relay `6aeb8add7` | none | `0xaad1850f6f90759167a4bfe611a0c55d4bac4ee2f6c35ff053a0177eb8d120ba` |
| relay_old_13 | `TransactionRelayedButRevertedByRecipient(address,address,address,address,bytes4,bytes)` | 3 | 2020-12-14 rif-relay `584cc51b5` | 2021-02-06 rif-relay `18aba8a59` | none | `0x58d8b7027cb95e3fffcc9429a508c39aae9d1d4d98bc441dd1b65195d051538d` |
| relay_old_14 | `TransactionRelayedButRevertedByRecipient(address,address,address,address,uint256,bytes4,bytes)` | 52 | 2020-12-19 rif-relay `c4523145c` | 2021-02-05 rif-relay `e183ee685` | none | `0xab020cde54d8b00cd036210f5b2129430bc9faf63fe49eb83b3a82be5aaf11ae` |

"Commits" counts the commits whose tree contains the declaration. "Last" is the newest such commit on any
branch, not a statement that the signature was deployed.

## Full history (blocks 615–9,419,977)

### Method change (on instruction)

The brief asks for one `eth_getLogs` per label. **This pass instead sends one `eth_getLogs` per 2,000-block chunk
with `topics: [[t0, t1, …, t18]]`**: all 19 topic0 values ORed in position 0, the five originals plus
relay_old_01 to relay_old_14. Each returned log is assigned a label locally by its topic0. Any topic0 outside the set
would abort the run; none occurred.

- It covered the whole usable window, 615 to head, including the last 365 days, so the older signatures were also
  searched there.
- Run: 2,684 s, 4,710 calls, 0 errors, no chunk halving. Head fixed at 9,419,977, as in the 365-day pass.
- Cross-checks against the per-label passes, matching on (transaction hash, log index):
  - Last 365 days: identical sets for all five labels (5 / 0 / 119 / 1,004 / 0).
  - `relay_ok` in blocks 615–5,700,614: identical (29 logs) to the stopped per-label pass.

### Totals

| Label | Whole window | Before the 365-day window | Last 365 d | Last 90 d | Emitters | First log block |
|---|---|---|---|---|---|---|
| relay_ok | 66 | 61 | 5 | 3 | 3 | 4,999,554 |
| relay_reverted | 1 | 1 | 0 | 0 | 1 | 6,016,217 |
| userop | 143 | 24 | 119 | 1 | 2 | 6,218,526 |
| safe_ok (all) | 6,485 | 5,481 | 1,004 | 202 | 237 | (2020-08) |
| safe_ok, 1 topic | 6,098 | 5,371 | 727 | 123 | 193 | |
| safe_ok, 2 topics | 387 | 110 | 277 | 79 | 48 | (2025-07) |
| safe_fail (all 1-topic) | 55 | 55 | 0 | 0 | 11 | (2020-11) |
| relay_old_01 … relay_old_14 | **0 each** | 0 | 0 | 0 | 0 | — |

- No log anywhere on the chain matches any of the 14 older relay signatures.
- 4 Safes emitted both safe_ok forms (193 + 48 − 4 = 237).

By calendar year:

| Year | relay_ok | relay_reverted | userop | safe_ok | safe_fail |
|---|---|---|---|---|---|
| 2020 | 0 | 0 | 0 | 217 | 3 |
| 2021 | 0 | 0 | 0 | 677 | 13 |
| 2022 | 0 | 0 | 0 | 515 | 37 |
| 2023 | 34 | 0 | 0 | 466 | 2 |
| 2024 | 19 | 1 | 17 | 824 | 0 |
| 2025 | 8 | 0 | 7 | 2,930 | 0 |
| 2026 (to 17 Nov) | 5 | 0 | 119 | 856 | 0 |

### Per calendar month (UTC; months with no logs for any label omitted; 2026-11 ends 17 Nov)

| Month | relay_ok | relay_reverted | userop | safe_ok 1-topic | safe_ok 2-topic | safe_fail 1-topic |
|---|---|---|---|---|---|---|
| 2020-08 | 0 | 0 | 0 | 5 | 0 | 0 |
| 2020-09 | 0 | 0 | 0 | 2 | 0 | 0 |
| 2020-10 | 0 | 0 | 0 | 38 | 0 | 0 |
| 2020-11 | 0 | 0 | 0 | 67 | 0 | 1 |
| 2020-12 | 0 | 0 | 0 | 105 | 0 | 2 |
| 2021-01 | 0 | 0 | 0 | 64 | 0 | 0 |
| 2021-02 | 0 | 0 | 0 | 59 | 0 | 0 |
| 2021-03 | 0 | 0 | 0 | 78 | 0 | 3 |
| 2021-04 | 0 | 0 | 0 | 64 | 0 | 0 |
| 2021-05 | 0 | 0 | 0 | 61 | 0 | 0 |
| 2021-06 | 0 | 0 | 0 | 48 | 0 | 0 |
| 2021-07 | 0 | 0 | 0 | 49 | 0 | 0 |
| 2021-08 | 0 | 0 | 0 | 64 | 0 | 0 |
| 2021-09 | 0 | 0 | 0 | 44 | 0 | 0 |
| 2021-10 | 0 | 0 | 0 | 42 | 0 | 0 |
| 2021-11 | 0 | 0 | 0 | 45 | 0 | 7 |
| 2021-12 | 0 | 0 | 0 | 59 | 0 | 3 |
| 2022-01 | 0 | 0 | 0 | 47 | 0 | 0 |
| 2022-02 | 0 | 0 | 0 | 23 | 0 | 0 |
| 2022-03 | 0 | 0 | 0 | 42 | 0 | 14 |
| 2022-04 | 0 | 0 | 0 | 63 | 0 | 17 |
| 2022-05 | 0 | 0 | 0 | 88 | 0 | 3 |
| 2022-06 | 0 | 0 | 0 | 64 | 0 | 0 |
| 2022-07 | 0 | 0 | 0 | 74 | 0 | 1 |
| 2022-08 | 0 | 0 | 0 | 61 | 0 | 0 |
| 2022-09 | 0 | 0 | 0 | 17 | 0 | 2 |
| 2022-10 | 0 | 0 | 0 | 9 | 0 | 0 |
| 2022-11 | 0 | 0 | 0 | 7 | 0 | 0 |
| 2022-12 | 0 | 0 | 0 | 20 | 0 | 0 |
| 2023-01 | 4 | 0 | 0 | 26 | 0 | 0 |
| 2023-02 | 0 | 0 | 0 | 38 | 0 | 0 |
| 2023-03 | 0 | 0 | 0 | 47 | 0 | 0 |
| 2023-04 | 0 | 0 | 0 | 47 | 0 | 0 |
| 2023-05 | 0 | 0 | 0 | 33 | 0 | 1 |
| 2023-06 | 0 | 0 | 0 | 25 | 0 | 0 |
| 2023-07 | 0 | 0 | 0 | 41 | 0 | 0 |
| 2023-08 | 0 | 0 | 0 | 19 | 0 | 1 |
| 2023-09 | 20 | 0 | 0 | 29 | 0 | 0 |
| 2023-10 | 6 | 0 | 0 | 65 | 0 | 0 |
| 2023-11 | 1 | 0 | 0 | 31 | 0 | 0 |
| 2023-12 | 3 | 0 | 0 | 65 | 0 | 0 |
| 2024-01 | 5 | 1 | 0 | 30 | 0 | 0 |
| 2024-02 | 6 | 0 | 0 | 31 | 0 | 0 |
| 2024-03 | 1 | 0 | 0 | 35 | 0 | 0 |
| 2024-04 | 0 | 0 | 4 | 42 | 0 | 0 |
| 2024-05 | 0 | 0 | 0 | 23 | 0 | 0 |
| 2024-06 | 0 | 0 | 0 | 58 | 0 | 0 |
| 2024-07 | 0 | 0 | 0 | 28 | 0 | 0 |
| 2024-08 | 6 | 0 | 13 | 39 | 0 | 0 |
| 2024-09 | 0 | 0 | 0 | 41 | 0 | 0 |
| 2024-10 | 1 | 0 | 0 | 54 | 0 | 0 |
| 2024-11 | 0 | 0 | 0 | 119 | 0 | 0 |
| 2024-12 | 0 | 0 | 0 | 324 | 0 | 0 |
| 2025-01 | 0 | 0 | 0 | 130 | 0 | 0 |
| 2025-02 | 0 | 0 | 0 | 102 | 0 | 0 |
| 2025-03 | 0 | 0 | 0 | 164 | 0 | 0 |
| 2025-04 | 0 | 0 | 5 | 605 | 0 | 0 |
| 2025-05 | 0 | 0 | 2 | 251 | 0 | 0 |
| 2025-06 | 3 | 0 | 0 | 496 | 0 | 0 |
| 2025-07 | 3 | 0 | 0 | 275 | 11 | 0 |
| 2025-08 | 2 | 0 | 0 | 146 | 24 | 0 |
| 2025-09 | 0 | 0 | 0 | 136 | 11 | 0 |
| 2025-10 | 0 | 0 | 0 | 232 | 44 | 0 |
| 2025-11 | 0 | 0 | 0 | 186 | 36 | 0 |
| 2025-12 | 0 | 0 | 0 | 53 | 28 | 0 |
| 2026-01 | 0 | 0 | 0 | 65 | 14 | 0 |
| 2026-02 | 0 | 0 | 18 | 40 | 17 | 0 |
| 2026-03 | 0 | 0 | 27 | 52 | 29 | 0 |
| 2026-04 | 0 | 0 | 50 | 58 | 27 | 0 |
| 2026-05 | 0 | 0 | 15 | 95 | 24 | 0 |
| 2026-06 | 0 | 0 | 6 | 78 | 16 | 0 |
| 2026-07 | 2 | 0 | 2 | 75 | 17 | 0 |
| 2026-08 | 0 | 0 | 0 | 56 | 11 | 0 |
| 2026-09 | 0 | 0 | 0 | 37 | 52 | 0 |
| 2026-10 | 0 | 0 | 0 | 48 | 18 | 0 |
| 2026-11 | 3 | 0 | 1 | 19 | 8 | 0 |

### relay_ok / relay_reverted (full history)

| Emitter | Logs | Blocks | Code (B) | relayManager (topic1) | Tx sender | Tied to RIF Relay? |
|---|---|---|---|---|---|---|
| `0x438ce7f1fec910588be0fa0facd27d82de1de0bc` | 55 ok + 1 reverted | 4,999,554–9,054,708 | 9,335 | `0xb2f45bc8a542cc04abb1df145bfdb0a2909109be` | `0xc67658a67c874ec7d442a545845cd37a666a3e9a` | yes: mainnet RelayHub in `rif-relay` `docs/contracts.md` @ `678066d` |
| `0xb3ea2ba45523d2eaf94d6d056200b09d202a12ad` | 8 | 7,637,052–7,852,042 | 9,720 | `0x4f7db26c17aa19e2fee67ff3e83d0b678e74ba0c` | `0xa565313acb1b6bc3e39c4d7077968d85a6b5188a` | no: not in either repo's history |
| `0xb277ef52c98e72e1f9afd4b36201d0b56368fec8` | 3 | 9,387,646–9,419,937 | 9,719 | `0x0b27c3b1536cf0e9783ebeba2912c9480789ec9f` | `0x28214e75c4e9b154ff5b0e99856c874aea7541a1` | no: not in either repo's history |

- Distinct relay managers (topic1): 3. Distinct transaction senders: 3, from all 66 transactions, not sampled.
- Each emitter has exactly one manager and one sender.
- The single `relay_reverted` log is at block 6,016,217, from `0x438c…de0bc`.
- relay_old_01 to relay_old_14 found no logs, so there is no table for them.

### userop (full history)

| Emitter | Logs | Code (B) |
|---|---|---|
| `0x5ff137d4b0fdcd49dca30c7cf57e578a026d2789` (v0.6 address) | 121 | 23,689 |
| `0x0000000071727de22e5e9d8baf0edac6f37da032` (v0.7 address) | 22 | 16,035 |

- Distinct senders (topic2): 21. The top emitter holds 84.6 % of logs.
- Non-zero paymaster (topic3): 127 of 143 (88.8 %). By paymaster:

  | Paymaster | Ops |
  |---|---|
  | `0x51672b4e…4e0b` | 102 |
  | zero | 16 |
  | `0x9d0021a8…1d98` | 7 |
  | `0xe3dc822d…a321` | 6 |
  | `0x77777777…834c` | 5 |
  | `0x6172442f…e32c` | 4 |
  | `0x66666666…c68b` | 1 |
  | `0xbd0334ac…17db` | 1 |
  | `0x734bde8b…b648` | 1 |

- success = false: 2 of 143 (1.4 %).
- Distinct bundlers (transaction senders): 7, from all 143 transactions, not sampled:

  | Bundler | Transactions |
  |---|---|
  | `0xdcdd0dde…8d54` | 114 |
  | `0x4337001f…8084` | 11 |
  | `0xb1bcca2a…ea1a` | 8 |
  | `0x4337002c…a93d` | 7 |
  | `0x4337003f…8d0e` | 1 |
  | `0x62733e85…3906` | 1 |
  | `0x7fd038e0…c830` | 1 |

### safe_ok / safe_fail (full history), with singleton check

I read storage slot 0 of each of the 43 distinct addresses in the top-20 emitter lists (365-day and full, safe_ok and
safe_fail) with `eth_getStorageAt` at `latest`. This is the slot where a Safe proxy stores its singleton. Each address
found was looked up in the current asset files of `safe-global/safe-deployments`, a shallow clone at `ca9cb0d`
(2026-11-05).

| Singleton (slot 0) | Code (B) | In safe-deployments | Top emitters pointing to it | Proxy code size |
|---|---|---|---|---|
| `0x3e5c63644e683549055b9be8653de26e0b4cd36e` | 23,800 | v1.3.0 `gnosis_safe_l2`, canonical, chain 30 listed | 15 | 171 B |
| `0x29fcb43b46531bca003ddc8fcb67ffe91900c762` | 24,421 | v1.4.1 `safe_l2`, canonical, chain 30 listed | 7 | 171 B |
| `0xd9db270c1b5e3bd161e8c8503c55ceabee709552` | 22,958 | v1.3.0 `gnosis_safe`, canonical, chain 30 listed | 2 | 1 × 171 B, 1 × 170 B |
| `0xe502b44b0f3981f883e03dfa1dff119753178b40` | 24,040 | **not found** | 18, including all 11 safe_fail emitters | 170 B |
| `0xa042c3543e6b546a34ece6411cd3e3093e7551ec` | 23,800 | **not found** | 1 (`0x12bf73da…a364`, 365 safe_ok logs) | 171 B |

The singleton is read from current state, not at the time of each log, so an upgraded Safe shows its current
singleton. For example, emitters now on v1.4.1 account for 205 one-topic and 198 two-topic logs.

Full-history top 20, safe_ok: the top emitter holds 25.9 %, the top three 38.8 %, 237 emitters in all.

| Emitter | Logs | Code (B) | Singleton |
|---|---|---|---|
| `0xe5e180156ecd41a04ae9aa60f8fb6187b92e95f2` | 1,677 | 171 | `0x3e5c…d36e` |
| `0xb338e11783bf90d4ff1661a3d4efa8d9f4412f82` | 476 | 170 | `0xe502…8b40` (not found) |
| `0x12bf73dadeafad42c0293752617c3cdc0b14a364` | 365 | 171 | `0xa042…51ec` (not found) |
| `0x4af1668ed7dd2d551a3650d4e7064d8c1f863d61` | 226 | 170 | `0xe502…8b40` (not found) |
| `0x73bcd685e91cabccda0874ad0591636d53c90d27` | 210 | 170 | `0xe502…8b40` (not found) |
| `0xcd6428224159c34a1b2b6670442542ba9ba13335` | 169 | 171 | `0x29fc…c762` |
| `0x5424a7ab788af9ec60e29efc7abac7c0a7f722ab` | 143 | 171 | `0x3e5c…d36e` |
| `0x24588f2859e6d2dfadd4d223b96b16edecaf8fcb` | 119 | 170 | `0xe502…8b40` (not found) |
| `0x1b39dd473b4e223e712e517c9d3bacb2c4ba9366` | 117 | 171 | `0x3e5c…d36e` |
| `0x525a134b58612571d33a57046f91d7eafb52fb5b` | 115 | 171 | `0x3e5c…d36e` |
| `0x267a6073637408b6a1d34d685ff5720a0cbcbd9d` | 98 | 171 | `0x3e5c…d36e` |
| `0x7919a33e21a79edcb54fec8cf1a68546bb97265a` | 93 | 171 | `0x3e5c…d36e` |
| `0x3c211c4de5d1f086c5014f6232514ea8775bd59e` | 85 | 170 | `0xe502…8b40` (not found) |
| `0x425d1d17c33bdc0615ea18d1b18cca7e14beeb58` | 85 | 171 | `0x3e5c…d36e` |
| `0x704c900140726f918dd26a6dc009f18b3283afd9` | 84 | 170 | `0xd9db…9552` |
| `0x15c8d7b6b122c46ec4966c737369cbfe4f95c65b` | 82 | 170 | `0xe502…8b40` (not found) |
| `0x538db8bdd683b941d6cee61d9a7a128d53c32522` | 82 | 171 | `0x3e5c…d36e` |
| `0x18bc35c3b74b35c70cff0ec14ad62f4a8c2e679c` | 73 | 170 | `0xe502…8b40` (not found) |
| `0x87a1399153e606c51d46cc462851107cf44290d3` | 68 | 170 | `0xe502…8b40` (not found) |
| `0xcdb4631c2b6643cc52aea41225eb2f8d5f368426` | 59 | 171 | `0x3e5c…d36e` |

Full-history safe_fail: 11 emitters, all with 170-byte code, all pointing to `0xe502…8b40` (not found). The top
emitter holds 45.5 % and the top three 70.9 %.

| Emitter | Logs |
|---|---|
| `0x3cc937ca0c1250f6a4cc544232b3f9cb389c7d56` | 25 |
| `0x39f0fa29af8b6c181a0675ac76ed53338ae8c4e5` | 7 |
| `0xf12f75af06f43edf88ad6313e4704b43a1e9cae8` | 7 |
| `0x777e7f712483b1e8654cc959f6c7e0ccdeaaf97f` | 3 |
| `0xb338e11783bf90d4ff1661a3d4efa8d9f4412f82` | 3 |
| `0x83bae857901ca1c9039760ddc60e1a25b648674c` | 3 |
| `0xa3e323091d97990ddf368f7d483d0d108d7a82d9` | 2 |
| `0x9ffb39fedd2e50261fdfa58d928305e51802a4e4` | 2 |
| `0x0afce056dc744e024ddf4a03c63700d9119ea0e1` | 1 |
| `0x786b91000a6ef2204dfce5aed415e67e42611c12` | 1 |
| `0xca872e2dc6a2f3c1aae7ea660b4913bbcd55ecec` | 1 |

The 43 checked addresses all emit safe_ok. They cover 5,044 of 6,485 safe_ok logs (77.8 %) and all 55 safe_fail logs. The
other 194 safe_ok emitters were not checked.

### False positives (full history)

- **relay_ok:** 2 of 3 emitters (11 of 66 logs) cannot be tied to RIF Relay from either repo's history.
  - Both have RelayHub-shaped logs: 2 topics, and data word 0 equals the transaction sender.
  - Their code is 9,720 and 9,719 B, against 9,335 B for the documented hub.
  - I do not say what they are.
- **userop:** both emitters are at the standard v0.6 and v0.7 EntryPoint addresses (addresses from memory). All 143 logs
  have 4 topics.
- **safe_ok / safe_fail:** 2 singletons are not in `safe-deployments`.
  - `0xe502…8b40` is used by 18 top emitters, including every safe_fail emitter, with 1,519 safe_ok and 55 safe_fail logs among the checked emitters.
  - `0xa042…51ec` is used by 1 emitter with 365 logs.
  - Those proxies emit the Safe event signatures, but I cannot tie the implementation to a Safe release from
    the deployments list.
  - The 1,441 safe_ok logs from unchecked emitters are tied only by signature.
- **Empty code** among top emitters: none, for any label.

### Files (full history)

`timings/usage/` contains:

- Raw logs: `<label>_full.csv` for every label, including the 14 empty `relay_old_*` files. The 365-day files are
  `<label>.csv`.
- Aggregates: `aggregate_full.json` and `aggregate.json`.
- Singleton check: `safe_singletons.json`.
- Signature history: `relay_signatures.json`, produced by `relay_sig_history.py`.
- The collection script: `usage_count.py`, with phases `step0`, `collect365`, `collectfull` (the stopped per-label pass),
  `aggregate`, `topics_extra`, `collectall`, `aggregate_full` and `safe_singletons`.
