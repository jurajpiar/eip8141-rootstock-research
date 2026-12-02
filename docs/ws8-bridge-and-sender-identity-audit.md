<!-- Source: https://claude.ai/artifact/8WttgnmskRmqxRqnGcpsbU | exported 2026-11-23 | links to sibling docs point at local files -->

# Bridge and sender identity audit for frame transactions (WS8)

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Findings in brief

- The Bridge reads the sender's public key in one place only: the BTC destination of a peg-out. Every authorisation check compares addresses.
- A frame sender with a secp256k1 signature behaves like a legacy sender. Any other sender halts at the key read with no reject event.
- A sender that has code is not recognised as a contract by the Bridge. Only the missing key stops it.
- The serious finding is outside the Bridge. A frame transaction that registers a rejected peg-in would create a refund peg-out whose receipt the PowHSM firmware cannot parse. That peg-out then holds back older peg-outs, and each signing attempt ends the federation node's process. All three points were confirmed by test on 18 November.
- Recommended for launch: three small Bridge changes. Refuse the two peg-out-creating methods from frame transactions, reject keyless peg-outs cleanly with a refund, and test explicitly for senders with code.
- The research plan's hypothesis that per-frame receipts break an HSM consumer goes from 23% to 97%. Claude's earlier correction of it was incomplete. The three Bridge changes are now a precondition for activating frame transactions.

## Scope and method

Code read: rskj master `36e3780` (the peg package is identical at PR #3558 head `49db5f1`), powpeg-node `b6df54a`, rsk-powhsm `df55641`, EIP-8141 at `dc5d5fa`.

Claude searched the peg, REMASC and native-contract packages for every place that reads something identifying the transaction or its sender: `getSender`, `getKey`, the class check for internal transactions, the local-call flag, `getValue` and `getHash`. Then it followed the transaction hash into the federation node and the PowHSM firmware.

Everything here is read in code. Nothing was run, apart from what the spike already tested (a secp256k1 sender pegs out, a keyless sender halts). Predictions were logged before reading, in row 29 of the [hypothesis log](hypothesis-log.md).

Not covered: the Bridge's BTC-side logic, the union bridge contract, and off-chain consumers such as the two-way-peg app and explorers.

## Sender and key reads in the Bridge

The Bridge receives one `Transaction` object per call. For a top-level call it is the transaction itself. For a call from a contract it is an `InternalTransaction` whose sender is the calling contract (`Program.java:1530`). In the spike, a frame call arrives as an adapter object (`FrameTxView`), so the answers below depend on what that adapter reports.

| Site | Reads | Used for | Effect for a frame transaction |
| --- | --- | --- | --- |
| `BridgeUtils.java:455` | Public key, via `tx.getKey()` | BTC destination of a peg-out (`releaseBtc`) | The only key read in the peg code. Works for a sender with a secp256k1 signature. Any other sender halts here with no reject event (spike Q2). |
| `BridgeUtils.java:496` | Exact class is `InternalTransaction` | Reject peg-outs from contracts (`BridgeSupport.java:884`), reject contract calls to federation-only methods (`Bridge.java:1588`), require a contract for flyover (`BridgeSupport.java:2803`) | A top-level frame call is not an internal transaction, so a sender that has code passes as an EOA. It then fails at the key read. |
| `BridgeUtils.java:502` | Sender address | Federation-only methods: `addSignature`, `receiveHeaders`, `updateCollections`, and `registerBtcTransaction` before RSKIP-199 | Address comparison only. A frame from a federator address would pass. The code comment states the intent: these calls must come from a transaction signed by the federator's key. |
| `FederationSupportImpl.java:438, 461`, `FeePerKbSupportImpl.java:59`, `LockingCapSupportImpl.java:61`, `AddressBasedAuthorizer.java:70` | Sender address | Votes and authorised changes | Address comparison only. No change needed if the adapter reports the true caller. |
| `UnionBridgeSupportImpl.java` (8 sites), `BridgeSupport.java:3009` | Sender address | Union bridge caller checks | Address comparison only |
| `BridgeSupport.java:875, 993, 1004` | Sender address | Peg-out refund destination and events | The refund goes to the frame sender. Correct. |
| `BridgeSupport.java:874, 3010` | `getValue()` | Peg-out amount | The adapter must report the frame's value, not a transaction total. |
| `BridgeSupport.java:999` | `getHash()` | Stored with each peg-out request | Two peg-out frames in one transaction store the same hash twice. Legacy transactions can never do this. Tested on 18 November: both requests are created and paid correctly. |
| `BridgeSupport.java:375` | `getHash()` | Creation hash of the refund peg-out when a peg-in is rejected | The hash that the federation node later looks up. See the next section. |
| `BridgeSupport.java:2906 to 2915` | Cast to `InternalTransaction`, origin hash | Flyover refund when the locking cap is exceeded | The origin hash is the top-level transaction, which could be a frame transaction. Same issue as the row above. |
| `Bridge.java:1660` | Local-call flag | Methods callable only through `eth_call` | The adapter must carry the flag. |
| `BridgeUtils.java:468` | Sender address and signature validity | Free Bridge transactions for the genesis federation | Disabled once `areBridgeTxsPaid` is active. Not relevant on mainnet. |

Three things follow.

- Authorisation in the Bridge is by address everywhere. It is safe for frames only if the adapter reports the EVM caller of the frame: the sender in a SENDER frame, the entry point `0xaa` in a DEFAULT or VERIFY frame. The spike showed that an adapter which always reports the sender lets a DEFAULT frame pass these checks.
- The public key is read in one place. RSKIP-690 (Draft) would add a second: its `releaseBtcTo` also derives the destination from the requester's key.
- A sender with code is not recognised as a contract. It is stopped only by the missing key, which is an accident of ordering and should not be relied on.

## Reads outside the Bridge

In rskj, nothing else reads the sender or the key in a way that matters for frames.

| Site | Reads | Effect for a frame transaction |
| --- | --- | --- |
| `Remasc.java:113` | Transaction is a `RemascTransaction` | A frame call to REMASC is refused, as any other transaction is |
| `co.rsk.pcc` native contracts | Local-call flag only | None |
| `Transaction.java:204` | Free Bridge transaction test | Not relevant on mainnet |

The federation node and the PowHSM do not read the sender. They read the transaction hash and its receipt, and that is where the audit found a problem.

### A frame transaction can create a peg-out the PowHSM will not sign

The chain of code is:

1. `registerBtcTransaction` has been callable by anyone since RSKIP-199 (`Bridge.java:562`).
2. When the registered peg-in is rejected with a refund, the Bridge builds the refund peg-out at once and stores the hash of the calling transaction as its creation hash (`BridgeSupport.java:375`, `3369`).
3. To sign, each federation node looks that hash up in the main chain and reads the transaction's receipt (`ReleaseCreationInformationGetter.java:49 to 63`), then passes the receipt to the PowHSM.
4. The PowHSM firmware accepts typed receipts only for types `0x01` to `0x04`, with four top-level fields and the logs in the fourth, to a depth of four (`auth_receipt.c:68, 93`, `auth_receipt.h:34`). A frame receipt is type `0x06` and has the form `[cumulative_gas_used, payer, [frame_receipt, ...]]`, with logs two levels deeper.
5. So if the calling transaction is a frame transaction, the PowHSM rejects the receipt and the refund is never signed.
6. The node sorts the peg-outs that are ready by creation block, newest first, and signs only the first one each round (`BtcReleaseClient.java:327 to 331`). A peg-out that always fails at the HSM stays first. Every peg-out created before it then waits until a newer one arrives, and resumes waiting once that one is signed.

If this reading is right, anyone could delay peg-outs by registering a refundable peg-in through a frame transaction. The node has a hard-coded skip for one old unprocessable peg-out on testnet (`pegoutIsUnprocessable`), which suggests the only remedy today is a node release.

The flyover path has the same exposure through the origin hash (`BridgeSupport.java:2915`) when the top-level transaction is a frame transaction.

This section is the reading as it stood before the test. The results follow.

This also corrects the research plan. It said peg-outs are created only in federation-sent `updateCollections` calls. That is true for user peg-outs since batching (RSKIP-271) and false for refunds.

### Test results, 18 November

Run by Claude Code on branches named `hsm-spike` in rskj, powpeg-node and rsk-powhsm. Full record in `HSM-FINDINGS.md`. No main code was changed.

**The refund case (run in regtest).** A peg-in with an invalid payload from a single-key address is rejected with a refund. Registered by a legacy, a type 2 and a frame transaction in turn, it creates one refund peg-out each time, and the stored creation hash equals the transaction hash in all three.

| Receipt | First byte | Top-level fields | Lists around the event topic |
| --- | --- | --- | --- |
| Legacy | `0xf9` | 6 | 4 |
| Type 2 | `0x02` | 4 | 4 |
| Frame | `0x06` | 3 | 6 |

**The firmware (run on the TCPSigner emulator, driven by the repository's own middleware).**

| Receipt | Firmware 6.0.0, unreleased (`df55641`) | Latest release 5.6.3 |
| --- | --- | --- |
| Legacy | Accepted | Accepted |
| Type 2 | Accepted | Rejected, `0x6A8B` |
| Frame | Rejected, `0x6A8B`, "Invalid transaction type 6" | Rejected, `0x6A8B` |

With the type check bypassed in a probe, the frame receipt fails on the four-level depth limit instead. Both obstacles are real.

**The blocking (run in powpeg-node with the real release client and signer, HSM client mocked).** When the newer of two peg-outs fails, the older one was never signed in six rounds. When the older one fails, the newer is signed once and the older is retried every round and never removed.

**Node shutdown (read, not run).** Every rejection raised the signer's unrecoverable-error event in the test. `ECDSAHSMSigner.java:164 to 168` notifies listeners on any HSM client exception, and `FedNodeRunner.java:150 to 152` registers a listener that shuts the node down. This was then tested, as described next.

**Node shutdown (run).** Four runs in powpeg-node, each in its own JVM so the real exit code is recorded.

| Test | Setup | Result |
| --- | --- | --- |
| Runner wiring | The real `FedNodeRunner.run()` to the end, with only the HSM client replaced by one that throws the rejection | Teardown ran and the process exited with 255, which is `System.exit(-1)`. With a client that signs, the process kept running. |
| Real client, frame receipt | The node's own HSM client, through the middleware, to the TCPSigner emulator | Rejected at the receipt stage (`0x6A8B`), reported as -101, thrown as `HSMAuthException`, exit 255 |
| Real client, legacy receipt | Same chain | Passed the receipt stage, failed at the Merkle proof (`0x6A96`, no valid block proof in the test), exit 255 |
| Restart | Two consecutive starts with the same peg-out waiting | Both exited with 255 on the first best block |

So a restart does not clear the condition. Nothing from the previous attempt is remembered, and the sign call comes again on the first best block after the node has synced. The legacy control also shows that any refusal by the HSM on a sign call ends the node, with the single exception of a version change.

What this adds up to: if frame transactions were activated without a guard, one transaction registering a refundable peg-in would put every federation node into an exit loop until a patched node is deployed. Limits of the evidence: the two runs with the real client used three test doubles (federation membership, the stored receipt bytes, and the HSM bookkeeping client), and none of this ran against a real federator setup or a real device.

Two consequences beyond frame transactions:

- The released firmware rejects type 2 receipts as well. Typed transactions (RSKIP-543 and 546) therefore need firmware 6.0.0 on every federator before they activate. The Bridge team has evidently planned for this, since typed-receipt support was added on 9 November.
- Which peg-in rejections refund (read): an invalid version 1 payload when a refund address is known, and a multisig sender when all outputs go to federations of one format. Exceeding the locking cap no longer refunds once RSKIP-379 is active, so the flyover exposure noted above is narrower than first written.

The sort and the sign call in `BtcReleaseClient.java` are at lines 329 and 332.

## Policy options and recommendation

### Frame receipts and the PowHSM

| Option | What changes | Assessment |
| --- | --- | --- |
| R1. The Bridge refuses, from a frame transaction, the methods that can create a peg-out keyed to the caller's hash: `registerBtcTransaction` and the flyover registration | A small consensus change in the Bridge, behind the frame activation | Recommended for launch. Users and federators keep using legacy transactions for these two methods and lose nothing. |
| R2. Teach the PowHSM firmware and the federation node to parse frame receipts | Firmware release to every federator, plus a node release | Needed only if frame transactions must ever create peg-outs. Slow. Can follow later. |
| R3. Give frame receipts the legacy shape | Departs from the EIP's receipt, and the firmware still rejects type `0x06` | Does not work |

### Senders without a secp256k1 key

This covers P256 or other signature schemes, and contract accounts.

| Option | Behaviour | Assessment |
| --- | --- | --- |
| K1. Leave as is | Peg-out halts, the frame's gas is charged, value stays with the sender, no event | Safe, and poor for users and wallets |
| K2. Clean rejection | The Bridge tests whether the caller has a usable key. If not, it emits a reject event with a new reason and returns the value, as RSKIP-185 does for small amounts | Recommended for launch. The Bridge is being changed for R1 anyway. |
| K3. A peg-out method with an explicit BTC destination | Any account, with or without a key, can peg out | The real answer for contract accounts. A separate RSKIP: RSKIP-690 does not provide it, since `releaseBtcTo` still derives the address from the key. |

For K2 the Bridge needs a definition of "has a key". Proposed: the transaction carries a secp256k1 signature whose recovered address equals the frame's caller. For a sponsored transaction that must be the sender's signature, never the payer's.

### Senders with code, and DEFAULT frames

- Add an explicit test instead of relying on the missing key. A top-level frame whose caller has code or a delegation should be rejected for peg-outs explicitly, with the value returned. The existing contract rejection emits an event and keeps the funds in the Bridge (RSKIP-185, "no refund for contract calls"), and that should not be copied for account senders.
- The adapter must report the EVM caller. In DEFAULT and VERIFY frames that is the entry point `0xaa`, which no authorisation list contains and which has no key. Bridge calls from those frames then fail closed.
- Account code that calls the Bridge with a `CALL` already arrives as an internal transaction and is treated as a contract, as today.

### What the launch set costs

R1, K2 and the explicit contract test are three small edits to the peg package. They need the Bridge team's review and their own tests. That moves "Bridge code must change" from an open question to a planned change.

## Open questions and tests

| Question | How to settle it |
| --- | --- |
| Does a frame transaction calling `registerBtcTransaction` on a refundable peg-in produce a peg-out the PowHSM refuses? | Prototype test in regtest, then feed the receipt to the PowHSM emulator in the rsk-powhsm repository |
| Does one unsignable peg-out hold back older ones? | Ask the Bridge team, or run the federation node against the case above |
| Which peg-in rejections create a refund, and how often do they occur? | Read `PeginEvaluator` and count refund events on mainnet |
| What happens with two peg-out frames in one transaction (same hash stored twice)? | Prototype test. Check the batch event and the two-way-peg app. |
| Does the firmware deployed today accept typed receipts at all? | Ask the Bridge team. The typed-receipt code cites RSKIP-543, which is not active yet. |
| How should "has a key" be defined for a delegated EOA sending a frame transaction? | Design decision, with the Bridge team |
| Would federators ever send frame transactions? | Ask the Bridge team. If never, R2 can wait indefinitely. |
| Do explorers and the two-way-peg app assume one peg-out request per transaction hash? | Ask their owners |

## Sources

- rskj master `36e3780`: `co/rsk/peg/Bridge.java`, `BridgeSupport.java`, `BridgeUtils.java`, `BridgeMethods.java`, `ReleaseRequestQueue.java`, the federation, fee-per-kb, locking-cap, vote and union packages, `co/rsk/remasc/Remasc.java`, `co/rsk/pcc`, `org/ethereum/vm/program/Program.java` and `InternalTransaction.java`
- powpeg-node `b6df54a`: `BtcReleaseClient.java`, `ReleaseCreationInformationGetter.java`
- rsk-powhsm `df55641`: `firmware/src/powhsm/src/auth_receipt.c`, `auth_receipt.h`
- EIP-8141 at `dc5d5fa`, Receipt Encoding
- RSKIPs 185, 199, 271, 543, 690 at `09bc60d`
- Spike results (questions 1 to 3) in this project
