# MAINNET-FINDINGS: mainnet data for the frame transaction design

Status: **Part A complete** (M1–M5). **Part B done**; the node was restarted and verified.

Brief: `TASK-mainnet-data.md`. Raw data and script: `timings/mainnet/` (`mainnet.py`, per-measurement CSV/JSON,
`run_*.log`). Every statement is marked **[run]** (measured in this run) or **[read]** (read from code or files).
Numbers only; no interpretation.

## Setup

- [run] Node: `web3_clientVersion` = `RskJ/9.1.0/Linux/Java17/SNAPSHOT-a1fd033d6`; `net_version` 30;
  `eth_syncing` false. `systemctl status rsk` (filtered to unit and jar): `rsk.service`,
  `loaded (/lib/systemd/system/rsk.service`, `active (running) since Tue 2026-11-17 11:16:49 UTC`, jar
  `/usr/share/rsk/rsk.jar` (`timings/mainnet/node_status.txt`). The node was not started, stopped or reconfigured.
- [run] Head fixed at **9,422,825** (`0x8fc7e9`, timestamp 1795016233 = 2026-11-18 15:37:13 UTC); used for every
  "at head" query. 90 days back: block 9,168,074. 365 days back: block 8,220,846 (first block with timestamp ≥ target).
- [run] Method: read-only JSON-RPC, one request at a time, from `timings/mainnet/mainnet.py`.
  - M1, M2, M5, the M4 logs and the first 600 M4 samples went through an SSH port-forward from the workstation.
    The median round trip was about 190 ms; the same call on the box takes 0.4–0.8 ms.
  - The SSH connection dropped at about 19:00 UTC and again 3 minutes after reconnecting. With your approval, the rest
    (the remaining 400 M4 samples and all of M3) ran on the box against `localhost:4444` under `nohup`, from a
    temporary `~/mainnet-run`. It used the same script, the same read-only calls and one request at a time.
  - That directory was copied back to `timings/mainnet/box/` (rsync checksum check: 0 differences) and deleted from
    the box. Nothing else was written on the box.
  - **This departs from the brief's "through an SSH port-forward".**
- [run] The node was running throughout and answered RPC at every check.
- [run] Topics and selectors computed with the node's `web3_sha3` (`timings/mainnet/step0.json`).

## M1. Minimum gas price [run]

- Current (head 9,422,825): **23,696,000 wei = 0.023696 gwei**.
- Last 365 days, every 1,000th block from the head back (1,202 samples, blocks 8,221,825–9,422,825):
  minimum 23,459,040 wei, median 23,696,000 wei, maximum 23,696,000 wei.
- Step changes: two between consecutive samples, located exactly by binary search:
  - 23,696,000 → 23,459,040 at block **8,555,825** (8,555,824 still 23,696,000);
  - back up at block **8,555,826** (value 23,693,630), and 23,696,000 again by the next sample (8,556,825).
    The exact block where it returned to 23,696,000 was not searched.
  The sampling every 1,000 blocks can miss changes shorter than 1,000 blocks.
- From the current value:

| | wei | gwei | 1 gwei exceeds? | 1.5 gwei? | 2 gwei? | 1,000 gwei? |
|---|---|---|---|---|---|---|
| 80 × min | 1,895,680,000 | 1.89568 | no | no | yes | yes |
| 100 × min | 2,369,600,000 | 2.3696 | no | no | no | yes |

## M2. How far above the minimum transactions pay [run]

- Every 50th block from the head back over 90 days: 5,096 blocks, 13,003 transactions, all blocks non-empty.
- REMASC identified from data as the `to` of the last transaction of every sampled block:
  `0x0000000000000000000000000000000001000008` (5,096 of 5,096 blocks; never seen in another position).
  Excluded: **5,096 REMASC**, **0 zero-gas-price**. Included: **7,907**.
- Every sampled block had `minimumGasPrice` 23,696,000.
- `gasPrice / block.minimumGasPrice` (nearest-rank percentiles):

| | p50 | p90 | p95 | p99 | max | > 2× | > 10× | > 50× | > 80× |
|---|---|---|---|---|---|---|---|---|---|
| all included (7,907) | 1.1001 | 1.32 | 1.54 | 2.532 | 53.33 | 245 (3.10 %) | 18 (0.23 %) | 1 (0.013 %) | 0 |
| excluding `to` = Bridge (6,804) | 1.2787 | 1.32 | 1.5402 | 2.785 | 53.33 | 244 | 18 | 1 | 0 |

- Minimum ratio 1.0 (one transaction at exactly the minimum); none below.
- 1,103 of the 7,907 included transactions go to the Bridge (`0x…01000006`); 1,100 of them at 26,065,600 wei
  (1.1×). Federation Bridge calls are not free in this window.
- Gas price (included): median **26,068,206 wei**; p10 26,065,600; p90 31,278,720; p99 60,000,000. Most common
  values: 26,065,600 (2,758), 30,300,001 (1,786), 31,278,720 (1,229), 26,068,206 (788), 25,000,000 (405).
  Median excluding Bridge-bound: 30,300,001 wei.
- Transaction `type` field: the node returns `"0x0"` for all 13,003.

## M3. Token holders who cannot pay for a transaction [run]

**Where it ran.** On the box, as you approved: logs, metadata and address queries ran from `~/mainnet-run` against
`localhost:4444`, read-only and one request at a time. The directory was copied back to `timings/mainnet/box/`
(checksums verified) and deleted from the box.

**Collection.** `Transfer(address,address,uint256)` (topic0 `0xddf252ad…f523b3ef`), topic-only `eth_getLogs` over blocks
8,220,846–9,422,825 in 5,000-block chunks.
- The node timed out (`-32011`) 63 times. On 3 chunks both attempts failed and the chunk was halved to 2,500 blocks.
  No range was skipped.
- Logs with exactly three topics: **614,056**, from **427** contracts.

**Step 1.** Top 8 by log count. `symbol()`, `name()`, `decimals()` and `totalSupply()` were called at head; raw return
values are in `box/out/m3_meta.json`. The next 8 by count are listed there too (9th:
`0xc1411567…6e1250aa`, 14,261).

| # | Token address | symbol() | name() | decimals() | totalSupply() (raw) | Transfer logs 365 d | distinct recipients | code bytes |
|---|---|---|---|---|---|---|---|---|
| 1 | `0x542fda317318ebf1d3deaf76e0b632741a7e677d` | WRBTC | Wrapped BTC | 18 | 141,485,984,019,482,083,814 | 150,745 | 799 | 1,763 |
| 2 | `0x2acc95758f8b5f583470ba265eb685a8f45fc9d5` | RIF | RIF | 18 | 1,000,000,000,000,000,000,000,000,000 | 121,100 | 3,291 | 16,400 |
| 3 | `0x779ded0c9e1022225f8e0630b35a9b54be713736` | USD₮0 | USD₮0 | 6 | 1,617,234,590,754 | 89,712 | 1,098 | 2,227 |
| 4 | `0xaf368c91793cb22739386dfcbbb2f1a9e4bcbebf` | USDT | USDT | 6 | 473,933,995,857 | 57,214 | 535 | 2,227 |
| 5 | `0xe700691da7b9851f2f35f8b8182c69c53ccad9db` | DOC | Dollar on Chain | 18 | 2,394,048,384,283,847,984,198,698 | 41,913 | 1,297 | 4,429 |
| 6 | `0xb5999795be0ebb5bab23144aa5fd6a02d080299f` | XUSD | XUSD | 18 | 761,359,496,653,429,595,706,222 | 23,016 | 280 | 7,896 |
| 7 | `0xef213441a85df4d7acbdae0cf78004e1e486bb96` | rUSDT | rUSDT | 18 | 780,771,065,652,000,000,000,000 | 17,132 | 387 | 13,739 |
| 8 | `0x3a15461d8ae0f0fb5fa2629e9da7d66a794a6e37` | USDRIF | RIF US Dollar | 18 | 2,141,802,404,357,633,542,023,390 | 17,005 | 1,200 | 855 |

**Step 2.** No token had more than 20,000 recipients (topic 2) in the window, so **no sampling** was done and every
recipient was queried. That is 8,887 (token, address) pairs: 6,250 distinct addresses, 489 of them with code.

**Steps 3–6.**
- **Queries:** `balanceOf` (`eth_call`), `eth_getBalance` and `eth_getCode` at head 9,422,825. `balanceOf` never
  failed. `eth_getTransactionCount` was called for every no-code or code address that holds ≥ 1 token and is below the
  largest threshold, so the "ever sent" column has no unknowns.
- **"≥ 1 whole token"** means `balanceOf` ≥ 10^decimals.
- **Thresholds:**

| Threshold | wei | RBTC |
|---|---|---|
| 52,000 gas × M2 median gas price (26,068,206 wei) | 1,355,546,712,000 | 0.000001355546712 |
| 21,000 gas × M2 median | 547,432,326,000 | 0.000000547432326 |
| 52,000 gas × head `minimumGasPrice` (23,696,000 wei) | 1,232,192,000,000 | 0.000001232192 |
| 21,000 gas × head `minimumGasPrice` | 497,616,000,000 | 0.000000497616 |

**No code (eth_getCode empty)**: holders of ≥ 1 whole token, and those below each RBTC threshold

| Token | holders ≥ 1 token | RBTC = 0 | < 52k @ median | < 21k @ median | < 52k @ min | < 21k @ min | of < 52k@median: ever sent tx | token balance median / p90 / total (< 52k@median) |
|---|---|---|---|---|---|---|---|---|
| WRBTC | 1 | 0 | 0 | 0 | 0 | 0 | 0 | – / – / 0 |
| RIF | 662 | 307 | 317 | 310 | 317 | 310 | 27 | 197.41 / 8,694.09 / 11,438,593.50 |
| USD₮0 | 238 | 91 | 95 | 94 | 95 | 93 | 7 | 12.00 / 105.00 / 4,535.33 |
| USDT | 90 | 18 | 21 | 19 | 21 | 19 | 7 | 4.98 / 35.45 / 507.09 |
| DOC | 341 | 35 | 47 | 40 | 45 | 39 | 29 | 10.00 / 900.00 / 72,130.97 |
| XUSD | 56 | 4 | 8 | 5 | 5 | 5 | 4 | 30.10 / 293.51 / 746.55 |
| rUSDT | 69 | 3 | 6 | 5 | 6 | 5 | 4 | 6.89 / 1,166.97 / 1,208.14 |
| USDRIF | 310 | 38 | 61 | 41 | 49 | 41 | 28 | 10.00 / 2,011.30 / 54,863.45 |

**With code**: holders of ≥ 1 whole token, and those below each RBTC threshold

| Token | holders ≥ 1 token | RBTC = 0 | < 52k @ median | < 21k @ median | < 52k @ min | < 21k @ min | of < 52k@median: ever sent tx | token balance median / p90 / total (< 52k@median) |
|---|---|---|---|---|---|---|---|---|
| WRBTC | 10 | 9 | 9 | 9 | 9 | 9 | 7 | 5.87 / 44.24 / 114.17 |
| RIF | 71 | 35 | 35 | 35 | 35 | 35 | 24 | 4,188.20 / 731,294.80 / 341,557,973.68 |
| USD₮0 | 34 | 26 | 26 | 26 | 26 | 26 | 19 | 571.94 / 100,539.24 / 882,344.39 |
| USDT | 10 | 5 | 5 | 5 | 5 | 5 | 4 | 14,972.27 / 74,076.74 / 114,506.36 |
| DOC | 44 | 33 | 34 | 34 | 34 | 34 | 19 | 345.45 / 68,245.78 / 942,110.83 |
| XUSD | 14 | 9 | 10 | 10 | 10 | 10 | 5 | 691.08 / 66,134.07 / 294,367.41 |
| rUSDT | 45 | 37 | 38 | 38 | 38 | 38 | 31 | 94.42 / 45,035.06 / 374,145.98 |
| USDRIF | 49 | 16 | 16 | 16 | 16 | 16 | 9 | 74.88 / 117,527.30 / 421,442.83 |


**Notes:**
- Each token's recipients include `0x000…000` with balance 0, which drops out of every count.
- RIF's recipients include `0x000…dead` (no code, holds RIF), which is counted in the RIF no-code row.
- "Ever sent tx" means `eth_getTransactionCount` > 0 at head. For addresses with code this is the account nonce, and
  what increments it was not examined.
- Per-address data: `box/out/m3_addresses.csv`. Results for every threshold, including "ever sent" at each: 
  `box/out/m3_result.json`.

## M4. Approve, then act [run]

**Where it ran.** Logs and the first 600 samples went through the tunnel. The SSH connection then dropped twice. With
your approval, the remaining 400 samples ran on the box against `localhost:4444` from a temporary `~/mainnet-run`,
using the same script, cache, seed, read-only calls and one request at a time.

**Counts.** `Approval(address,address,uint256)` (topic0 `0x8c5be1e5…c7c3b925`) over 90 days, blocks
9,168,074–9,422,825, keeping logs with exactly three topics:
- total **23,634**, from 65 emitting contracts;
- **1,057** distinct owners (topic 1).

| Month (UTC; first block of the month by timestamp) | Logs |
|---|---|
| 2026-08 (from 9,168,074) | 3,555 |
| 2026-09 (from 9,200,420) | 9,137 |
| 2026-10 (from 9,286,001) | 7,119 |
| 2026-11 (from 9,373,549 to head) | 3,823 |

**Sample.** A seeded random 1,000 logs (`random.Random(8141).sample`), covering 964 distinct transactions. For each,
`eth_getTransactionByHash` gives sender, nonce, block and `to`. The next 10 blocks (b+1 … b+10) are then read with
full transactions; transactions later in the approval's own block are not counted. All 1,000 had 10 blocks available
before head. Data: `timings/mainnet/box/m4_sample.csv`.

| | Count / 1,000 | Gap in blocks (median) |
|---|---|---|
| (a) same sender, later tx to the approved spender (topic 2) within 10 blocks | **193** (19.3 %) | 3 |
| (b) same sender, any later tx within 10 blocks | **392** (39.2 %) | 3 |

Gap histogram (blocks 1–10):

| Gap | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) | 37 | 59 | 21 | 21 | 10 | 21 | 7 | 4 | 6 | 7 |
| (b) | 62 | 104 | 50 | 42 | 35 | 44 | 22 | 15 | 7 | 11 |

**Who sent the approvals:**
- Sender with code (`eth_getCode` at head): **0**.
- Transaction `to` ≠ the token: **847**. Of these:
  - 321 have owner = sender;
  - 526 have owner ≠ sender (the approval was emitted for another owner during a call to some other contract).
- `to` = token: 153, all with owner = sender.
- Most common `to` among the 847: `0x0b14ff67…b3947a` 144, `0x0906896e…69aaa681e` 69, `0xd1895084…f74db9947` 68,
  `0x4dd5b344…61016fe77f` 63.
- Most common owners: `0x2bee6167…9047d49` 143, `0x93beac98…fc5b30e3` 54. Two of the top `to`
  addresses (`0x0906…681e`, `0x4031…9716`) also appear as owners.

| Subset | n | (a) | (b) |
|---|---|---|---|
| `to` = token | 153 | 93 | 116 |
| `to` ≠ token | 847 | 100 | 276 |

**What was not done.** Code at the owner address was not queried, only at the sender. Transactions in the approval's
own block after the approval were not counted.

## M5. Refunds created inside registerBtcTransaction

### Definitions [read]
- From `rskj` `BridgeEvents.java`, with topics from `web3_sha3` [run]:

| Event | Signature | Indexed | topic0 |
|---|---|---|---|
| `release_requested` | `release_requested(bytes32,bytes32,uint256)` | `rskTxHash`, `btcTxHash` | `0x7a7c2948…57bcc790` |
| `rejected_pegin` | `rejected_pegin(bytes32,int256)` | `btcTxHash`; `reason` in data | `0x708ce1ea…626053d6` |
| `unrefundable_pegin` | `unrefundable_pegin(bytes32,int256)` | `btcTxHash`; `reason` in data | `0x35be155c…c185a7` |

- `registerBtcTransaction` is declared in `BridgeMethods.java` as `(BYTES, INT, BYTES)`, and `int` canonicalises to
  `int256` (`SolidityType.IntType.getCanonicalName`). The selector of `registerBtcTransaction(bytes,int256,bytes)`
  is `0x43dc0656` [run].
- Reason codes:
  - `RejectedPeginReason`: 1 PEGIN_CAP_SURPASSED, 2 LEGACY_PEGIN_MULTISIG_SENDER, 3 LEGACY_PEGIN_UNDETERMINED_SENDER,
    4 PEGIN_V1_INVALID_PAYLOAD, 5 INVALID_AMOUNT.
  - `NonRefundablePeginReason` (the `unrefundable_pegin` event): 1 LEGACY_PEGIN_UNDETERMINED_SENDER,
    2 PEGIN_V1_REFUND_ADDRESS_NOT_SET, 3 INVALID_AMOUNT, 4 OUTPUTS_SENT_TO_DIFFERENT_TYPES_OF_FEDS.
- In the current code, `release_requested` is emitted in the same transaction as the refund in
  `generateRejectionReleaseFromFederation` (`BridgeSupport.java:3374`, reached from `refundTxSender` during
  `registerBtcTransaction`). It is also emitted in peg-out batching (`:1439`) and in SVP (`:1173`).

### Collection [run]
- `eth_getLogs` with the three topic0s ORed, no address filter, blocks 0 to 9,422,825 in 5,000-block chunks.
  - The node timed out (`-32011 Execution has got timeout out.`) 20 times; every retry succeeded.
  - 76,571 logs, all emitted by `0x0000000000000000000000000000000001000006`.
- Confirmed as the Bridge by calling it: `getFederationSize()` at head returns 9.
- `eth_getTransactionByHash` for all 39,294 distinct transactions behind these logs, giving the top-level input
  selector, `from` and `to`. Internal calls are not visible this way: a contract calling the Bridge would show the
  contract's own selector.

### Results [run]

| | Full history (from 0) | Last 365 days (from 8,220,846) |
|---|---|---|
| `release_requested`, total | 2,035 | 239 |
| … in transactions with selector `updateCollections()` | 2,033 | 239 |
| … in transactions with selector `registerBtcTransaction` (item 1) | **2** | **0** |
| `rejected_pegin` (item 2) | 37,268: reason 3 ×14,977, reason 5 ×22,291 | 2: reason 3 ×2 |
| `unrefundable_pegin` | 37,268: reason 1 ×14,977, reason 3 ×22,291 | 2: reason 1 ×2 |

- **Pairing:** every `rejected_pegin` has an `unrefundable_pegin` in the same transaction for the same `btcTxHash`.
  The pairs are (rejected 5, unrefundable 3) ×22,291 and (rejected 3, unrefundable 1) ×14,977.
- **No other reasons:** no rejected reasons 1, 2 or 4 and no unrefundable reasons 2 or 4 were seen. The first
  `rejected_pegin` is at block 6,223,964.
- **Few BTC transactions:** the 37,268 rejection events concern only **9 distinct BTC transactions**
  (`timings/mainnet/m5_rejected_by_btc_tx.json`):

| btcTxHash | events | reason | blocks | distinct senders |
|---|---|---|---|---|
| `0xa756f7dc…fa2dd02` | 14,975 | 3 | 6,677,786–7,080,390 | 7 |
| `0x463ec4fe…585b877b` | 9,607 | 5 | 7,107,420–7,237,173 | 6 |
| `0x5fe15408…cf62f9` | 8,814 | 5 | 7,239,655–7,338,030 | 7 |
| `0xb286e89f…3495be` | 2,292 | 5 | 7,185,898–7,237,173 | 3 |
| `0xed212847…100be1e` | 1,243 | 5 | 7,209,114–7,237,173 | 3 |
| `0x1c1fc598…c59bfc` | 334 | 5 | 7,316,497–7,338,077 | 1 |
| `0x0c84e424…cbe5e6` | 1 | 5 | 6,223,964 | 1 |
| `0xb4dcaabf…ba6b738` | 1 | 3 | 8,488,103 | 1 |
| `0xc0eea300…ba2175` | 1 | 3 | 8,488,233 | 1 |

- **Item 1, the two `release_requested` logs in `registerBtcTransaction` transactions:**
  - block 2,745,770, tx `0x352e7ef2…75cd0747`, sender `0x7b197517908e9a434c0c69e8d42e8b74f8b86992`;
  - block 2,851,909, tx `0xf7596309…bf9c8325`, sender `0x7370d587e0958812257d22fc61862e30d12e8207`.
- **Item 3, membership:** from `getFederationSize()` (9) and `getFederatorPublicKeyOfType(i, "rsk")` for i = 0…8 at
  head. Each key was decompressed locally (secp256k1) and hashed with the node's `web3_sha3`; the address is the last
  20 bytes.
  - `0x7b19…6992` **is** a current member (index 3). `0x7370…8207` **is not**.
  - `getRetiringFederationSize()` returns −1, so no retiring federation was checked.
  - `getFederationAddress` returns a BTC address and was not used.
- **Item 4:** both transactions have `to` = the Bridge.
- The nine member addresses and keys are in `timings/mainnet/m5_result.json`.

## Earlier box-only files copied [run]

To `timings/disk-raw/` (rsync from `jurajpiar-02:~`): `disk-results/` (including `run/disk-raw.csv`, 4,637,227
bytes; `run/disk-raw-d4rerun.csv`; meta, scan, preflight and measure logs; db manifests and du/mtime before and
after; `restart.txt`) and `disk-init/` (`run-phase.sh`, `no-jacoco.gradle`). Not copied: `~/frame-spike` (its
`.java`/`.gradle`/`.sh` files are byte-identical to the local `rskj-disk` worktree on `fee-spike-disk`, checked
with `rsync -c --dry-run`), `~/rskj` (clean upstream `master` at `a1fd033d6`), `~/environment.txt`,
`~/block-number`, `~/DEPLOY_STATUS` (provisioning files, not read), `~/install.log` (not read, per brief).

## What did not work, or departs from the brief

- [run] **SSH.** The first SSH attempt was refused by the agent's permission check. The next failed because
  gpg-agent was not running; after launching it, the box accepted the smartcard key, but the PIN prompt cannot reach a
  non-interactive shell. You opened the connection yourself each time.
- [run] **Connection drops.** The connection dropped twice (about 19:00 UTC, then 3 minutes later). With your
  approval, M4 (last 400 samples) and all of M3 ran on the box (see Setup).
- [run] **Node timeouts.** `eth_getLogs` hit its execution timeout (`-32011`) 20 times in M5 and 63 times in M3. All
  were retried; 3 M3 chunks were halved. No block range was skipped.
- [read] **M5 item 1.** Top-level selectors only. A `registerBtcTransaction` reached through another contract would not
  be counted, and internal calls were not traced.
- [run] **M5 item 3.** Membership is against the current federation at head. There is no retiring federation
  (`getRetiringFederationSize` = −1). Past federations were not checked.
- [run] **M1.** Sampling every 1,000 blocks can miss shorter changes. The exact block of the second step's return to
  23,696,000 was not searched.

## Part B. Validation cost on uncached state [run]

### Protections and node handling
- **Run.** One `nohup` script on the box, `timings/mainnet/partB/run-partb.sh`. Its EXIT trap always unmounts,
  writes the after-manifest and starts `rsk`, so an SSH drop could not leave the node down.
- **Steps.** In order:
  1. `sudo systemctl stop rsk`, then wait for no `rsk` java process (`systemctl is-active` printed `failed` after
     the stop, both times);
  2. manifest, `du -sb` and newest-file time of `/var/lib/rsk/database/mainnet`;
  3. the three protections, exactly as in the first disk run;
  4. build and run;
  5. unmount;
  6. manifest, `du` and newest file again;
  7. `sudo systemctl start rsk`;
  8. wait for RPC.
- **The three protections:**
  1. **Kernel:** bind mount at `/mnt/rskdb-ro` with `mount -o remount,bind,ro` (`ro,relatime,discard`). A test
     `touch` there failed with "Read-only file system", and the script aborts if it succeeds.
  2. **RocksDB / MapDB:** `DiskReadOnlyRocksDataSource` (`openReadOnly`, every write throws) and MapDB
     `readOnly().fileLockDisable()`.
  3. **Overlay:** `DiskOverlayDataSource` under the trie store.
- **Same classes as the first run.** The three files on the box had the same sha256 as `fee-spike-disk` at
  `4ec903708`. The new harness `PartBValidationTest.java` (`timings/mainnet/partB/`) reuses
  `DiskStateTimingTest.preflight()`, which checks native secp256k1, no JaCoCo and no `rsk` java process.
- **Attempt 1 (20:02 UTC)** failed before reading any state. `DiskStateTimingTest.openDb()` builds a child block with
  `difficulty.longValue()`, and mainnet difficulty (6.82×10²¹ at the run block) no longer fits a `long`
  ("A block difficulty must be positive or zero"). Part B does not execute transactions, so attempt 2 opens the
  database the same way but without that block. Same classes, same mount-path check.
- **Attempt 1 integrity:** manifest identical, `du` 214,297,044,228 before and after. The node restarted and answered
  RPC 10 s later.
- **Attempt 2 (20:03:38–20:06:50 UTC):** test passed.

| Check (attempt 2) | Before | After |
|---|---|---|
| `du -sb` | 214,297,546,646 | 214,297,546,646 |
| Newest file | 1795032218.1858 `blooms/MANIFEST-004472` | same |
| Manifest (7,994 entries, path/size/mtime/mode/owner) | sha256 `5b1522f1c2550b51…` | identical (`cmp`) |

- **After the run:** `rsk` active, and RPC answered 10 s after the start (`eth_blockNumber` 0x8fc9dd). Later checks:
  `eth_syncing` false, and the head moved to 0x8fc9e8.
- **Downtime:** about 20:02:14–20:02:42 and 20:03:38–20:07:00 UTC.
- **Clean-up:** `~/partb` and the added test file were removed from the box after copying
  (`timings/mainnet/partB/box/`, rsync checksum check: 0 differences).

### Method
- **State:** best block 9,423,325 (`c0ba9796…`), state root `f1fa0950…`. rskj states cache configured at 1,000,000
  entries.
- **Uncached sample:** `sync; echo 3 > /proc/sys/vm/drop_caches` (Cached fell from 3.4 GB to about 94 MB), then a
  fresh view with an empty rskj states cache and fresh trie objects, then one timed sequence.
- **Cached sample:** the same sequence again right after, on a fresh `Repository` over the same view, so the rskj
  states cache and page cache are warm.
- **Counts:** 200 uncached + 200 cached per series, so 2,000 page-cache drops.
- **What "distinct trie nodes" means:** distinct keys the trie store asked for, counted above the states cache.
  "RocksDB gets" are reads that reached RocksDB, which has no block cache. Long values such as code count as one key.
- **Targets** (all from data, checked in the harness before timing):
  - **Safes:** all 87 distinct Safe proxies from `timings/usage/safe_ok.csv` resolved. Each has 170–171 bytes of
    proxy code. The implementation address is from proxy slot 0, with 22,958–24,421 bytes of code at that address
    (7 distinct implementations; 77 of 87 Safes point to `0x29fcb43b…` or `0x3e5c6364…`).
  - **Storage keys:** listed with `getStorageKeys`. The 87 Safes have 8–45 keys each. Only 3 have ≥ 16, so the
    16-slot series cycles over those 3. Every read slot exists (all reads non-null).
- **balanceOf slot:** for each of 200 holders per token (holders with a non-zero balance in M3), `balanceOf` was run
  in-harness through `ReversibleTransactionExecutor` with a recording repository. The slot is the storage read whose
  value equals the returned balance. It was found for 200/200 holders on each token. WRBTC and RIF read 1 storage slot
  per call; USD₮0 reads 3. Only the balance slot was timed.
- **Sponsored sequence:**
  - sender: one of 200 no-code addresses from M3 with RBTC > 0 (all exist);
  - payer: a Safe;
  - reads: `getAccountState(sender)`, `getAccountState(payer)`, `getCode(payer)`, then 4 distinct existing payer
    storage slots.
- **Gas** uses today's rskj `GasCost` values: SLOAD 200, BALANCE 400, CALL 700, EXTCODESIZE 700. How operations map
  to opcodes is my choice; it is not a protocol rule:
  - Safe code: CALL + SLOAD (slot 0) + DELEGATECALL = 1,600;
  - k slots: 200·k;
  - balanceOf slot: 200;
  - sponsored sequence: 400 + 400 + 700 + 4·200 = 2,300.

### Results
| Series | Mode | n | median µs | p90 µs | p99 µs | distinct trie nodes (median / max) | RocksDB gets (median) | gas today | ns/gas (median) |
|---|---|---|---|---|---|---|---|---|---|
| 1_safe_proxy_and_impl_code | uncached | 200 | 57,483.1 | 68,679.4 | 403,530.3 | 43 / 47 | 43 | 1600 | 35,927 |
| 1_safe_proxy_and_impl_code | cached | 200 | 73.0 | 135.0 | 1,357.7 | 43 / 47 | 0 | 1600 | 46 |
| 2_safe_slots_k1 | uncached | 200 | 33,040.7 | 41,175.3 | 54,978.7 | 24 / 27 | 24 | 200 | 165,204 |
| 2_safe_slots_k1 | cached | 200 | 41.1 | 82.9 | 471.8 | 24 / 27 | 0 | 200 | 206 |
| 2_safe_slots_k16 | uncached | 200 | 82,237.7 | 101,633.8 | 116,631.8 | 56 / 68 | 56 | 3200 | 25,699 |
| 2_safe_slots_k16 | cached | 200 | 117.9 | 163.3 | 20,671.3 | 56 / 68 | 0 | 3200 | 37 |
| 2_safe_slots_k2 | uncached | 200 | 37,258.8 | 45,285.3 | 51,266.2 | 26 / 31 | 26 | 400 | 93,147 |
| 2_safe_slots_k2 | cached | 200 | 32.3 | 82.9 | 109.6 | 26 / 31 | 0 | 400 | 81 |
| 2_safe_slots_k4 | uncached | 200 | 43,560.7 | 51,832.8 | 62,017.4 | 30 / 40 | 30 | 800 | 54,451 |
| 2_safe_slots_k4 | cached | 200 | 40.6 | 87.8 | 121.9 | 30 / 40 | 0 | 800 | 51 |
| 2_safe_slots_k8 | uncached | 200 | 49,018.7 | 61,422.4 | 79,101.5 | 34 / 48 | 34 | 1600 | 30,637 |
| 2_safe_slots_k8 | cached | 200 | 52.7 | 90.6 | 127.1 | 34 / 48 | 0 | 1600 | 33 |
| 3 balanceOf RIF | uncached | 200 | 32,977.2 | 38,932.5 | 56,189.5 | 36 / 39 | 36 | 200 | 164,886 |
| 3 balanceOf RIF | cached | 200 | 34.7 | 78.6 | 106.3 | 36 / 39 | 0 | 200 | 173 |
| 3 balanceOf WRBTC | uncached | 200 | 24,003.3 | 30,470.3 | 39,927.9 | 32 / 36 | 32 | 200 | 120,016 |
| 3 balanceOf WRBTC | cached | 200 | 30.6 | 38.7 | 100.3 | 32 / 36 | 0 | 200 | 153 |
| 3 balanceOf USD₮0 | uncached | 200 | 19,015.7 | 24,440.6 | 28,390.0 | 30 / 33 | 30 | 200 | 95,079 |
| 3 balanceOf USD₮0 | cached | 200 | 27.4 | 38.5 | 92.2 | 30 / 33 | 0 | 200 | 137 |
| 4_sponsored_sequence | uncached | 200 | 64,044.0 | 75,394.3 | 85,042.4 | 49 / 58 | 49 | 2300 | 27,845 |
| 4_sponsored_sequence | cached | 200 | 70.4 | 118.2 | 155.4 | 49 / 58 | 0 | 2300 | 31 |

- **Sponsored sequence, per-step medians:**
  - uncached: sender account 23,848 µs, payer account 20,842 µs, payer code 1,492 µs, 4 slots 18,491 µs;
  - cached: 21.3, 13.7, 7.5 and 21.7 µs.
- **Node counts:** the same in both modes, because each sample starts from fresh trie objects. In cached samples no
  read reached RocksDB; the states cache served them all.
- **Totals:** 115,138 RocksDB gets and 20,550,848 value bytes read over the whole run.
- **Raw data:** `timings/mainnet/partB/box/run/partb-raw.csv`. Log: `partb-meta.txt`.
- **Box-specific:** the database is on a Hetzner network volume, so uncached times hold for this box only.
