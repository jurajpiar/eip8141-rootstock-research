# HANDOFF-mainnet: mainnet data (TASK-mainnet-data.md)

Full tables: `MAINNET-FINDINGS.md`. Raw data and script: `timings/mainnet/` (`mainnet.py`; on-box run output in
`timings/mainnet/box/`). Numbers only.

## Status
- **Part A done** (M1–M5).
- **Part B done:** node stopped twice, for about 0.5 and 3.4 minutes. DB manifest identical; restarted and synced.
- **Disk CSVs:** the earlier box-only results were copied to `timings/disk-raw/`.
- **No git work:** no commits and no pushes; `EIP-8141-on-rsk/` is not a repository.

## Node and method
- **Node:** `jurajpiar-02`, `RskJ/9.1.0/Linux/Java17/SNAPSHOT-a1fd033d6`, chainId 30, synced. `rsk.service`, jar
  `/usr/share/rsk/rsk.jar`. Never stopped or reconfigured.
- **Head:** fixed at 9,422,825 (2026-11-18 15:37:13 UTC). 90 days back: 9,168,074. 365 days back: 8,220,846.
- **Method:** read-only RPC, one request at a time. M1, M2, M5 and part of M4 went through the SSH tunnel. After two
  connection drops, the rest of M4 and all of M3 ran on the box (user-approved) from a temporary directory, which has
  been deleted.

## Results
- **M1:** `minimumGasPrice` is 23,696,000 wei (0.023696 gwei) at head, and across 1,202 samples over 365 days.
  - The only deviation: 23,459,040 at block 8,555,825, and 23,693,630 at 8,555,826.
  - 80× = 1.89568 gwei; 100× = 2.3696 gwei.
  - 1 and 1.5 gwei exceed neither multiple; 2 gwei exceeds 80× but not 100×; 1,000 gwei exceeds both.
- **M2:** 5,096 sampled blocks, 7,907 transactions (excluded: 5,096 REMASC, 0 zero-price).
  - Ratio to the minimum: p50 1.100, p90 1.32, p95 1.54, p99 2.53, max 53.3.
  - Above 2×: 3.10 %; above 10×: 0.23 %; above 50×: 1 transaction; above 80×: 0.
  - Median gas price 26,068,206 wei. All transactions have `type` 0x0.
  - 1,103 of them are Bridge calls, which pay 26,065,600.
- **M3:** 614,056 three-topic Transfer logs from 427 contracts. The top 8 are WRBTC, RIF, USD₮0, USDT, DOC, XUSD,
  rUSDT and USDRIF.
  - All recipients were queried (8,887 pairs, no sampling needed).
  - No-code holders of ≥ 1 token below 52k gas × median gas price, out of all no-code holders:
    - RIF 317 / 662
    - USD₮0 95 / 238
    - USDRIF 61 / 310
    - DOC 47 / 341
    - USDT 21 / 90
    - XUSD 8 / 56
    - rUSDT 6 / 69
    - WRBTC 0 / 1
  - At the other three thresholds most counts move by 0–7. The exception is USDRIF, which falls to 41 at 21k gas.
    The other thresholds and the with-code rows are in the findings.
- **M4:** 23,634 Approval logs in 90 days (Aug 3,555; Sep 9,137; Oct 7,119; Nov 3,823), 1,057 distinct owners.
  - Sample of 1,000: (a) next tx to the spender within 10 blocks: 19.3 %; (b) any tx: 39.2 %. Median gap 3 blocks.
  - Senders with code: 0. `to` ≠ token: 847; owner ≠ sender: 526.
- **M5:** Bridge confirmed at `0x…01000006`.
  - `release_requested` in `registerBtcTransaction` txs: **2** in full history (blocks 2,745,770 and 2,851,909),
    **0** in the last 365 days. One sender is a current federation member; one is not.
  - `rejected_pegin`: 37,268 events (reason 3 ×14,977, reason 5 ×22,291), each paired with an `unrefundable_pegin`,
    covering only 9 distinct BTC transactions. In the last 365 days: 2.
  - Peg-out `release_requested`: 2,033 of 2,035 are in `updateCollections` transactions.
- **Part B:** read-only disk harness with the same three protections. Script `timings/mainnet/partB/run-partb.sh`,
  harness `PartBValidationTest.java`.
  - Attempt 1 failed before reading state: the old `openDb()` overflows a `long` on today's difficulty.
  - Attempt 2 completed. For both attempts the manifest and `du` were identical before and after.
  - 200 uncached + 200 cached samples per series, state at block 9,423,325. Medians, uncached → cached:
    - Safe proxy + implementation code: 57.5 ms → 73 µs, 43 nodes.
    - Safe slots, k = 1 / 2 / 4 / 8 / 16: 33.0 / 37.3 / 43.6 / 49.0 / 82.2 ms uncached (24 / 26 / 30 / 34 / 56
      nodes); 32–118 µs cached.
    - balanceOf slot: RIF 33.0 ms, WRBTC 24.0 ms, USD₮0 19.0 ms uncached (30–36 nodes); about 30 µs cached.
    - Sponsored sequence: 64.0 ms → 70 µs, 49 nodes.
  - Gas at today's prices: 200 per slot, sequence 2,300. The opcode mapping is mine; see the findings.
  - Uncached times are specific to this box (Hetzner network volume).
