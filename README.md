# Frame Transactions (EIP-8141) on Rootstock: research record

Internal research notes for designing EIP-8141 frame transactions on Rootstock. Nothing here is published, and nothing should be posted to the EIP repository, the Ethereum Magicians thread or any public channel without an explicit decision by the author.

Last updated: 19 November 2026.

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
| [Draft RSKIP](docs/draft-rskip-frame-transactions.md) | First full draft. Each position is marked Settled, Proposed or Open. |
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

Local only. Only `frame-spike` has been pushed, to a personal remote. Do not push the others.

- rskj: `frame-spike`, `fee-spike`, `fee-spike-amd64`, `fee-spike-disk`, `pool-spike`, `hsm-spike`, `receipt-spike`, `conformance-spike`, `fixes-spike`.
- powpeg-node: `hsm-spike`.
- rsk-powhsm: `hsm-spike`.

`fixes-spike` is the most complete: it contains the receipt encoding, atomic batches, transient storage, the six introspection opcodes and the fixes from the conformance run.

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
