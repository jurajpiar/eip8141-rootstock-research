# Task: fix the prototype's known bugs and rerun the conformance tests

Paste this into Claude Code, or tell it: "read TASK-fixes.md and do it". It follows `CONFORMANCE-FINDINGS.md` and `RECEIPT-FINDINGS.md`.

## Why
The conformance run found five bugs in the prototype (21 failing cases), and two earlier notes left gaps. The conformance run was kept free of fixes so that it stayed a clean measurement. This task makes the fixes, then measures again. A prediction for the rerun is already logged, so report what you find and do not interpret it.

## Guardrails
- Local only. No git push. No comments, issues or pull requests on any public repository.
- rskj work goes in a new worktree `rskj-fixes` on a new branch `fixes-spike` created from `conformance-spike`. Do not modify other worktrees or branches.
- Prototype code may change. Nothing under `co/rsk/peg` in main code may change.
- One commit per fix, so each can be reviewed and reverted alone. Each fix gets its own unit tests in addition to the conformance cases.
- Do not change the conformance harness's comparison rules to make a case pass. If the harness is wrong, say so and fix it in a separate commit with the reason.
- podman for containers. Do not print secrets or environment variables.

## Part 1: the five bugs (EIP-8141 at `dc5d5fa`)
1. **B1, missing opcodes.** Implement `FRAMEDATALOAD` (0xb1), `FRAMEDATACOPY` (0xb2), `SIGPARAM` (0xb4) and `SIGDATACOPY` (0xb5) as the EIP's Introspection section specifies, including every exceptional-halt condition, and their gas (3 for `FRAMEDATALOAD`; `CALLDATACOPY` rules for the two copies; 2 for `SIGPARAM`). They are defined only inside a frame transaction.
2. **B2, approval context.** The approval context (`payer`, `sender_approved`) must be journalled with state changes, so that reverting a call, a frame or an atomic batch restores it. Today it is restored only when a frame fails.
3. **B3, default code.** Default code runs when the resolved target's own code hash is empty. A target that carries an EIP-7702 delegation runs the delegated code, even if that code is empty. Decide from the target's own code, not from the code reached after following the delegation.
4. **B4, expiry frames.** Enforce the static rules: `flags == 0`, `value == 0`, `limits.state == 0`, data length 8, at most one expiry verifier frame per transaction.
5. **B5, field limits.** Enforce `nonce < 2**64 - 1`, `max_fee < 2**256`, `max_priority_fee_per_gas < 2**256`, and the other static constraints of the EIP's Constraints section if any are still missing. List the ones you checked.

## Part 2: two gaps from earlier notes
6. **State-gas introspection values.** Implement the proposal: `FRAMEPARAM` 0x09 (state-gas limit) returns the frame's declared `limits.state`; `FRAMEPARAM` 0x0b (state gas used) returns 0 for a completed frame and halts for the current or a later frame, as the EIP says for used values; `TXPARAM` 0x0c (state gas left) returns the current frame's declared `limits.state`. These are Rootstock's stand-ins under one gas pool, so mark them clearly in the code.
7. **Self-destruct list.** `RECEIPT-FINDINGS.md` part 4 noted that the executor's `deletedAccounts` set is not journalled per frame for any revert. Make a reverted frame, and an unrolled atomic batch, discard the self-destructs made inside it. Add tests for a frame that self-destructs and reverts, and for a batch that unrolls after one of its frames self-destructed.

## Part 3: measure again
1. Rerun the full conformance harness on `fixes-spike` against the same fixtures (`f6c11c6db`). Report the same tables as before, and list:
   - which of the 21 bug cases now pass;
   - any case that passed before and fails now (regressions), with the cause;
   - what the 15 known-deviation cases and the 6 unregistered-deviation cases do now. The 2 introspection cases should change; say how.
   - the 7 cases that passed only because an opcode was missing: do they pass for the right reason now?
2. Rerun the earlier frame tests (spike, fee, pool, HSM, receipt, batch). List anything that no longer passes.
3. Fill the fixtures again from the pull request's current head (it was `4391c9570` when last seen; record what it is now) and run the harness on them. Report only the differences from the `f6c11c6db` run: cases added, removed, or whose expected result changed, and for each changed case what the prototype does. Say which files of the reference implementation changed between the two commits, and summarise the rule changes in `APPROVE` and gas in plain words. Do not change the prototype to follow the newer commit: just report.

## Output
1. `FIXES-FINDINGS.md` in the root of `EIP-8141-on-rsk/`: one section per fix (what was wrong, what changed, which classes, which tests), then the three measurements. Mark statements run or read.
2. `HANDOFF-fixes.md`: a short summary.
3. Logs and reports under `timings/fixes/`.
4. Commits on `fixes-spike`. List the hashes, one per fix.

## Done when
All seven items have a commit or an explicit "could not fix, because", and part 3 has its three results. Then stop.
