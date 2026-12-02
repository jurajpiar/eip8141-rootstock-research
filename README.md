# Frame Transactions (EIP-8141) on Rootstock: research record

Internal research notes for designing EIP-8141 frame transactions on Rootstock. Nothing here is published, and nothing should be posted to the EIP repository, the Ethereum Magicians thread or any public channel without an explicit decision by the author.

Last updated: 23 November 2026.

## Layout

| Path | What it holds |
| --- | --- |
| `docs/` | The research documents, exported from Claude as Markdown. Links between them point at the files here. |
| `tasks/` | The briefs given to the terminal Claude Code instance, one per test or measurement. |
| `findings/` | The raw records those runs returned, with a short handoff for each. |
| `tools/convert_docs.py` | Turns Claude Markdown exports into the files in `docs/`. |
| `incoming/` | Drop zone for raw exports. Ignored by git. |

Code lives elsewhere. The prototype is a set of local branches in the rskj clone, the federation node and the PowHSM clone (see below). Measurement data (`timings/`) stays in the parent folder.

## Documents

Read in this order for the argument, or start with the draft RSKIP for the current position.

| Document | Purpose |
| --- | --- |
| [Research plan](docs/research-plan.md) | Questions, workstreams, status, decisions taken. |
| [Hypothesis log](docs/hypothesis-log.md) | Append-only history of every belief change, with predictions logged before each test. |
| [Draft RSKIP](docs/rskip-frame-transactions.md) | The consensus rules, in the format and at the length of the RSKIP repository. |
| [Proposal analysis](docs/frame-transactions-proposal-analysis.md) | How firm each position is (Settled, Proposed or Open), the evidence, the open questions and the test record. |
| [Specification sheet](docs/frame-transactions-spec-sheet.md) | Constants, encodings and formulas for implementers. Restates the RSKIP. |
| [Transaction pool policy](docs/frame-transactions-pool-policy.md) | Stage 1 admission rules, miner rules and what was tested. Not consensus. |
| [Deviation register](docs/ws2-deviation-register.md) | Every rule of EIP-8141 read against Rootstock, with the conformance results. |
| [Fee and gas model](docs/ws3-fee-and-gas-model.md) | WS3: constants, base fee reading, measurements. |
| [Receipts, transfer logs, introspection](docs/ws4-receipts-transfer-logs-introspection.md) | WS4: receipt encoding and the user-visible open rows. |
| [Mempool and DoS policy](docs/ws5-mempool-and-dos-policy.md) | WS5: stage 1 admission rules and what was tested. |
| [Existing work and use cases](docs/ws6-ws9-existing-work-and-use-cases.md) | WS9 and WS6: related RSKIPs, RIF Relay, usage counts. |
| [Gaps in the EIP](docs/ws7-eip-gaps.md) | WS7: internal list of points the EIP text leaves open. |
| [Bridge and sender identity audit](docs/ws8-bridge-and-sender-identity-audit.md) | WS8: what the Bridge reads from a sender, and the receipt and PowHSM finding. |
| [Brief for the Bridge team](docs/bridge-team-brief.md) | Short hand-over of the federation node and HSM behaviour. |

## Pinned versions

All work is pinned to these. Re-pin before relying on any result.

| What | Version |
| --- | --- |
| EIP-8141 (`ethereum/EIPs`) | `dc5d5fa` (1 November 2026) |
| rskj master | `36e3780` |
| rskj typed-transaction PR #3558 | head `49db5f1` |
| RSKIPs | `09bc60d` |
| powpeg-node | `b6df54a` |
| rsk-powhsm | `df55641` (firmware 6.0.0, unreleased; latest release 5.6.3) |
| Ethereum reference tests (`ethereum/execution-specs` PR #3936) | `f6c11c6db`, rechecked at `4391c9570` |

## Prototype branches

The rskj branches are pushed to the private repo [jurajpiar/rsk-frame-transactions](https://github.com/jurajpiar/rsk-frame-transactions), whose default branch is `fixes-spike`. Each has a draft pull request against `pr3558` (the head of rskj PR #3558, `49db5f1`, which every spike is built on), so its diff shows only the spike work. The pull requests are for reading, not merging. The powpeg-node and rsk-powhsm branches are local only.

| Repository | Branch | Pull request |
| --- | --- | --- |
| rskj | `fixes-spike` | [#11](https://github.com/jurajpiar/rsk-frame-transactions/pull/11) |
| rskj | `conformance-spike` | [#12](https://github.com/jurajpiar/rsk-frame-transactions/pull/12) |
| rskj | `receipt-spike` | [#13](https://github.com/jurajpiar/rsk-frame-transactions/pull/13) |
| rskj | `hsm-spike` | [#14](https://github.com/jurajpiar/rsk-frame-transactions/pull/14) |
| rskj | `pool-spike` | [#15](https://github.com/jurajpiar/rsk-frame-transactions/pull/15) |
| rskj | `fee-spike-disk` | [#16](https://github.com/jurajpiar/rsk-frame-transactions/pull/16) |
| rskj | `fee-spike-amd64` | [#17](https://github.com/jurajpiar/rsk-frame-transactions/pull/17) |
| rskj | `fee-spike` | [#18](https://github.com/jurajpiar/rsk-frame-transactions/pull/18) |
| rskj | `frame-spike` | [#19](https://github.com/jurajpiar/rsk-frame-transactions/pull/19) |
| powpeg-node | `hsm-spike` | Local only |
| rsk-powhsm | `hsm-spike` | Local only |

`fixes-spike` is the most complete: it contains the receipt encoding, atomic batches, transient storage, the six introspection opcodes and the fixes from the conformance run. It does not contain the last commits of `fee-spike-amd64` (handoff notes) and `fee-spike-disk` (the disk-backed state harness and its findings).

## Findings and tasks

`tasks/` holds the brief for each run and `findings/` the record it produced:

| Run | Brief | Record |
| --- | --- | --- |
| On-chain usage count | `TASK-usage-count.md` | `USAGE-FINDINGS.md`, `HANDOFF-usage.md` |
| Receipt encoding, peg-out frames, atomic batches | `TASK-receipt-batch.md` | `RECEIPT-FINDINGS.md`, `HANDOFF-receipt.md` |
| Mainnet data | `TASK-mainnet-data.md` | `MAINNET-FINDINGS.md`, `HANDOFF-mainnet.md` |
| Conformance against Ethereum's tests | `TASK-conformance.md` | `CONFORMANCE-FINDINGS.md`, `HANDOFF-conformance.md` |
| Prototype fixes and rerun | `TASK-fixes.md` | `FIXES-FINDINGS.md`, `HANDOFF-fixes.md` |
| HSM firmware and federation node tests | kept in the parent folder | kept in the parent folder |

## Refreshing `docs/`

The documents are written and edited in Claude. To refresh the files here:

1. Open each doc in Claude, use its Export menu, choose Markdown, and save the file into `incoming/`. File names do not matter.
2. Run `python3 tools/convert_docs.py` from the repo root. Add `--strict` to fail on any unmatched title or unmapped link.
3. Read the `REVIEW` lines it prints before committing.

Redactions that must survive a re-export go in `tools/redactions.json`.

If a file in `docs/` is edited by hand, the next export overwrites it. Decide which copy is canonical before editing in both places.
