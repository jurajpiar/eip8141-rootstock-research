# Task: run Ethereum's EIP-8141 tests against the Rootstock prototype

Paste this into Claude Code, or tell it: "read TASK-conformance.md and do it". Start it after `TASK-mainnet-data.md` is running or done: that one has a deadline and this one does not.

## Why
`ethereum/execution-specs` pull request 3936 (head `f6c11c6db`, 16 November 2026, not merged) contains a draft reference implementation of EIP-8141 and a test suite under `tests/bogota/eip8141_frame_transactions/` (22 test files, about 137 test functions, many parametrised). Its reference hash `9bc38a368881fa52e1a1a9970274e6511874d13f` is the blob hash of `EIPS/eip-8141.md` at `dc5d5fa`, the commit all our work is pinned to. So each test states what Ethereum's reference does for the exact text we implemented.

The project's goal is that a frame transaction behaves the same to the user on Rootstock as on Ethereum, while gas values, fees and encodings may differ. This task finds every behavioural difference we have not noticed. Predictions are already logged, so report what you find and do not interpret it.

## Guardrails
- Local only. No git push from any repository. No comments, issues or pull requests on any public repository: this work is not public.
- rskj work goes in a new worktree `rskj-conformance` on a new branch `conformance-spike` created from `receipt-spike`. Do not modify other worktrees or branches.
- Test code and test harness only. If a case fails because of a prototype bug, do NOT fix the prototype in this task: record it. (Fixes come later, so that this run stays a clean measurement.)
- execution-specs is externally sourced: clone only `https://github.com/ethereum/execution-specs`, fetch `pull/3936/head`, record the commit. Install its Python tooling in an isolated environment (a virtualenv or a podman container), not system-wide.
- Use podman for anything that needs a container. Do not print secrets or environment variables.

## Step 1: get the tests into a usable form
1. Check out the pull request head and fill the EIP-8141 tests into fixtures with the repository's own tooling (the fork is called Bogota there). Prefer blockchain-test fixtures that carry the full pre-state, the block with the encoded transactions, and the full post-state.
2. Record: how many fixtures per test file, whether filling worked for all, the tool versions, and anything that had to be worked around.
3. If filling cannot be made to work in a reasonable effort, fall back to reading the test sources and the reference implementation directly, and say so.

## Step 2: classify every test case
For each test function (and each parametrised case where they differ in kind), put it in exactly one class, naming the known deviation from the list at the end of this file where relevant:

- **A. Behaviour, gas-independent.** Validity rules, modes and flags, approval rules, caller and origin, target resolution, default code, signatures, introspection values, transient storage, atomic batches, value transfer, VERIFY staticness, expiry frames, deployment.
- **B. Behaviour, but the case as written depends on Ethereum's gas numbers** (hard-coded frame limits tuned to Ethereum costs, assertions on exact gas used). The behaviour is in scope; the numbers are not.
- **C. Ethereum-only rules that Rootstock deliberately replaces or drops:** state gas (EIP-8037), warm and cold access (EIP-2929), blobs, block access lists, the EIP-7708 log, the calldata floor, base-fee burning, block gas accounting before refunds. Out of scope; just count them and name the register row.

## Step 3: run classes A and B on the prototype
Build a harness that, for each case: loads the fixture's pre-state (balances, nonces, code, storage) into a regtest world state on the prototype, executes the fixture's frame transaction, and compares against the fixture's post-state.

Compare only what the compatibility goal covers:
- whether the transaction is valid or invalid;
- storage of every account in the post-state (most tests record their observations in storage);
- nonces, and code presence;
- per-frame status and the payer, where the fixture or the test source gives them;
- logs, excluding the EIP-7708 transfer logs.

Do not compare: balances (fees differ), gas used, state roots, receipt bytes, block hashes.

Practical points:
- The fixtures' transactions are signed for Ethereum's chain ID. Configure the harness for that chain ID if the prototype allows it. If a case must be changed (gas limits raised because Rootstock's costs differ, or anything else in the signed payload), re-sign it with the test key from the fixture tooling and mark the case "adjusted", stating exactly what changed. Never adjust anything other than gas limits and fee fields.
- Class B cases: raise frame gas limits generously, then compare behaviour only.
- Rootstock rules that will reject an otherwise fine case (the block gas limit of 10,000,000, the gas price ceiling of 100 times the minimum gas price, P256 signatures, non-empty blob hashes): record these as "rejected by a known Rootstock rule", with the register row. They are expected.
- Run the simplest files first, so that results exist early: `test_static_validity`, `test_approval_edges`, `test_transient_storage`, `test_frame_transactions`, then the rest.

## Step 4: explain every difference
For each case where the prototype's observable result differs from the fixture, decide which it is, with the evidence:
1. **Prototype bug:** the prototype does not do what the EIP and our own notes say it should.
2. **Known deviation:** already a row in the register. Name the row.
3. **Unregistered deviation:** Rootstock differs for a reason nobody had written down. These are the main output of this task. Describe each precisely: the rule, what Ethereum's reference does, what the prototype does, and why.
4. **Harness or translation problem:** the comparison itself is wrong. Fix the harness and rerun; do not count these.
5. **Unclear:** say what would settle it.

Also record, from reading the reference implementation, any rule it implements that is not in the EIP text at `dc5d5fa`, or that reads the text differently from the prototype.

## Output
1. `CONFORMANCE-FINDINGS.md` in the root of `EIP-8141-on-rsk/`:
   - a table per test file: cases in classes A, B, C; of A and B, how many ran, passed, were adjusted, were rejected by a known Rootstock rule, differed;
   - the list of differences by kind (step 4), each with the test name and evidence;
   - what could not be run and why.
2. `HANDOFF-conformance.md`: a short summary.
3. The harness, the fixtures used and logs under `timings/conformance/` (fixtures may be large: keep them out of git, list their checksums).
4. Commits on `conformance-spike`. List the hashes.

## Done when
Every test file has its table row, and every difference has a kind. If the work is too large for one sitting, finish the four simplest files completely, write the findings for those, and stop with a clear list of what remains.
