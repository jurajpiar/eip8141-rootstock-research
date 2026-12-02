<!-- Source: https://claude.ai/artifact/PeVzVv9C5btrg15MsWsRZ1 | exported 2026-11-23 | links to sibling docs point at local files -->

# Gaps in EIP-8141 found from the Rootstock work (WS7, internal)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Findings in brief

This is an internal note. Nothing in it has been posted to the EIP repository, the discussion thread or anywhere else.

- The EIP has not changed since the commit we pinned on 1 November.
- Of thirteen candidates collected during the work, seven survive as gaps in the EIP's text and six are dropped.
- Three of the seven affect behaviour or tooling: whether a skipped SENDER frame is checked for approval, a rolled-back frame that still reports success, and the missing rule for a transaction-level status.
- Two are editorial, and two matter mainly to chains other than Ethereum.
- Two candidates Claude had carried since the fee work were already answered in the text we pinned.
- Claude could not check whether any of the seven has been raised already. Only the first 20 posts of the discussion thread were read, and no open pull requests.

## What changed in the EIP since the pin

Nothing. Claude read the public repository at `3db38a37` (17 November). The last commit to `EIPS/eip-8141.md` is still `dc5d5fa` of 1 November, the commit all our work is pinned to. The deviation register needs no change, and the draft RSKIP can pin the same commit.

The draft had been changing quickly before that: 20 commits between 20 August and 1 November, including the move to a `max_fee` budget, the expiry verifier as a standard contract, and block gas counted before refunds. Seventeen quiet days are not a sign that it has settled.

Not checked: open pull requests against the EIP, which could carry pending changes. The discussion thread on Ethereum Magicians was read only as far as its first 20 posts, which end in February 2026.

## Gaps that survive

Seven points are not addressed in the text at `dc5d5fa`. Claude could not establish whether anyone has raised them already, for the reason given above. Five came from implementing the rules on the prototype, and two from reading the EIP against Rootstock.

### 1. A skipped SENDER frame and the approval check

**Text.** A SENDER frame requires `sender_approved`, "If not, the transaction is invalid". That sentence sits inside the step "Execute a call". Skipped frames of an atomic batch "are not executed".

**Gap.** Take a batch of a DEFAULT frame followed by a SENDER frame, placed before any approval. If the DEFAULT frame fails, the SENDER frame is skipped. Under one reading the approval check never runs and the transaction is valid. Under the other it is invalid. The same transaction is invalid under both readings if the DEFAULT frame succeeds. So the text leaves validity depending on a reading, and under the first reading on whether a non-VERIFY frame fails.

**Evidence.** The prototype had to pick one. It does not check skipped frames.

**Suggested wording.** State that the `sender_approved` requirement applies when a SENDER frame is about to execute and is not evaluated for a skipped frame. Or make a SENDER frame inside a batch that precedes approval statically invalid.

### 2. A frame whose effects were undone still reports success

**Text.** When a batch unrolls, "Executed frame receipts retain their execution status and execution gas used, with empty logs and zero state gas used." `FRAMEPARAM` status returns 1 for success.

**Gap.** A frame that succeeded and was then rolled back reports status 1, in the receipt and to later frames through `FRAMEPARAM`. A later frame, such as a paymaster's post-operation frame, that checks one frame's status learns that it succeeded when its effects no longer exist. A receipt reader cannot tell either, because the batch flags are in the transaction and not in the receipt.

**Evidence.** Implemented as written. The prototype's rebuilt receipt view shows status 1 with no logs for such frames.

**Suggested wording.** Either a distinct status for "executed, then unrolled", or a note in Security Considerations that code reading a batch frame's status must also check every other frame of the batch.

### 3. No rule for the transaction-level status

**Text.** "An interface that has to present a single status for the transaction therefore derives it, rather than reading it from the receipt."

**Gap.** No derivation is given. `eth_getTransactionReceipt` has a `status` field that wallets and explorers read. Clients and libraries will each choose a rule, and they may differ: success when no frame failed, when the last frame succeeded, or when any SENDER frame succeeded.

**Evidence.** The prototype needed a rule and uses "success when no frame has status 0".

**Suggested wording.** Define the derivation in the EIP, or point to the execution API specification that will.

### 4. "Reverts" in one step, "fails" in another

**Text.** Step 1 says "If a frame's execution reverts, its state changes and approval context are discarded", and marks later batch frames as skipped. Step 3 says "If a frame is part of an atomic batch and it fails". The VERIFY rule spells out "reverting or halting exceptionally".

**Gap.** Read literally, step 1 does not cover an exceptional halt. The intent is clearly any failure.

**Suggested wording.** Use "fails (reverts or halts exceptionally)" in all three places.

### 5. The batch rollback trigger is described twice

**Text.** Step 1 marks later frames as skipped "if this frame has the atomic batch flag set". Step 3 unrolls when any frame of the batch fails.

**Gap.** The two agree in effect, because the last frame of a batch has no later frames in it. A reader has to work that out. Editorial.

**Suggested wording.** Keep the rule in step 3 only and have step 1 refer to it.

### 6. Systems that key on the transaction hash

**Text.** Backwards Compatibility covers `ORIGIN`, `GASPRICE` and gas estimation.

**Gap.** Until now a transaction made at most one top-level call. Contracts, precompiles and off-chain services may key records to the transaction hash on that assumption. A frame transaction can make several top-level calls to the same target under one hash.

**Evidence.** Rootstock's Bridge stores the transaction hash with each peg-out request. A frame transaction with two peg-out frames stored the same hash twice. Nothing broke in that case, but the assumption exists in consensus code.

**Suggested wording.** One sentence in Backwards Compatibility: a transaction hash no longer identifies a single top-level call.

### 7. The expiry verifier's deployment assumes a chain that accepts its transaction

**Text.** The verifier is deployed by a presigned legacy transaction with no chain ID and a gas price of 1,000 gwei. The EIP notes that omitting EVM execution "could be problematic on non-mainnet situations in case a different contract is used".

**Gap.** A chain that rejects transactions without a chain ID, or that caps the gas price, cannot produce the contract at that address by this method. Rootstock caps the price at 100 times the block minimum by a block validity rule.

**Evidence.** Read in rskj. Not run.

**Suggested wording.** Note that chains unable to include the deployment transaction may install the same runtime code at the same address by other means. This matters for Ethereum only as a courtesy to other chains.

### Ranking

Points 1 to 3 affect behaviour or tooling and are worth raising. Points 4 and 5 are editorial. Points 6 and 7 are most relevant to chains other than Ethereum.

### What Ethereum's draft reference implementation does

Added later on 18 November. Pull request 3936 in `ethereum/execution-specs` (head `f6c11c6db`, 16 November, not merged) contains a reference implementation of EIP-8141 and a test suite. Its tests target exactly the EIP text we pinned.

Claude read its frame loop (`frame_interpreter.py`). On three of the points above it does what the prototype does:

- **Point 1:** a skipped frame is passed over before the approval check, so a skipped SENDER frame is not checked.
- **Point 4:** a batch unrolls on any failure status, revert or halt.
- **Dropped candidate on transient storage:** it is cleared before every executed frame, inside a batch as well.

Point 2 also holds there: an executed frame keeps its status after the batch unrolls.

So the risk that Rootstock diverges on points 1 and 4 is lower than the text alone suggested. The text is still ambiguous, and a pull request can change before it merges.

## Candidates dropped

| Candidate | Why dropped |
| --- | --- |
| `GASPRICE` is a lower bound on the price paid | Already in the text we pinned. Backwards Compatibility says so and warns contracts that reimburse `gas * GASPRICE`. Added on 22 October. Claude carried this as a gap for two days without re-reading that section. |
| A tight `max_fee` does not mean a zero tip | The same behaviour seen from the wallet's side. Covered by "Payer Fee Exposure" and the fee budget text. |
| Whether transient storage is cleared between frames of one batch | The text is unambiguous: cleared between frames, with no exception for batches. Implemented as written. |
| The self-destruct list of unrolled frames. Retracted on 18 November as a prototype gap: the fixes task read the code and found no defect, and five new tests pass. | An implementation detail of the prototype, covered by "state changes" in the EIP. The prototype's own gap here (the list is not journalled per frame) is ours to fix. |
| State-gas rules that cannot apply under one gas pool | A Rootstock deviation, recorded in the register. Not a gap in the EIP. |
| The EIP-7708 transfer log | Likewise a Rootstock deviation |

## What to do with this

Nothing has been posted anywhere. The options, with what each would reveal:

| Option | What it reveals |
| --- | --- |
| Keep it internal and use it in the RSKIP | Nothing. The RSKIP must pin down points 1 to 3 for Rootstock in any case, since a second implementation needs a definite rule. |
| Share with colleagues working on the same EIP | Nothing outside the company |
| Raise points 1 to 5 upstream | That someone has implemented the batch rules closely enough to find them. They are generic and say nothing about Rootstock. A comment under a personal account is still public and attributable. |
| Raise points 6 and 7 upstream | That Rootstock is working on frame transactions. Both rest on Rootstock's Bridge and its gas price rule. |

Before anything is raised, the rest of the discussion thread and the open pull requests should be read, so that nothing already answered is repeated. Claude read only the first 20 posts.

There is a reason to raise points 1 to 3 at some stage: if the EIP settles them differently from the prototype, Rootstock's implementation would diverge from Ethereum's on behaviour that users can observe, which the compatibility goal rules out. Raising them early is the way to influence the answer.

## Sources

- ethereum/EIPs at `3db38a37` (17 November 2026): history and text of `EIPS/eip-8141.md`, last changed at `dc5d5fa`
- [EIP-8141 discussion thread](https://ethereum-magicians.org/t/frame-transaction/27617), first 20 posts only
- `RECEIPT-FINDINGS.md`, part 4: the eight points recorded while implementing atomic batches
- Earlier notes in this project: fee and gas, [deviation register](ws2-deviation-register.md), [Bridge audit](ws8-bridge-and-sender-identity-audit.md)
