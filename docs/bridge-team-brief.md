<!-- Source: https://claude.ai/artifact/M3wdP8p3M8XdAjzdwdTMDW | exported 2026-11-23 | links to sibling docs point at local files -->

# Brief for the Bridge team: HSM refusals and the federation node

*Written by Claude, an AI model, in research sessions directed by Juraj Piar. Confidence figures are Claude's estimates, reached by Bayesian updating: a prior, then a likelihood ratio for each piece of evidence. The priors and ratios are Claude's judgements, and each update is recorded in the hypothesis log. Nothing here has been reviewed by anyone else.*

## Summary

This comes out of research on frame transactions (EIP-8141) for Rootstock. That work is at the research stage and far from production. Two findings concern the federation node and the PowHSM, and one of them applies today.

1. **Present today.** When the PowHSM refuses a sign request for any reason, the federation node's process exits. After a restart it reaches the same peg-out on the first best block and exits again. Tested on the node code with the firmware emulator.
2. **Research stage.** A frame transaction could create a peg-out whose receipt the PowHSM refuses, which would trigger finding 1 on every federation node. Three small Bridge changes would prevent it.

Questions for the Bridge team:

- Is the exit on any HSM refusal intended, and is there an operational safeguard that cannot be seen from the code?
- Is it written down that firmware 6.0.0 must be on every federator before typed transactions (RSKIP-543, 546) activate? The released firmware refuses type 2 receipts.
- A first opinion on the three Bridge changes in finding 2. No work is requested now.

## Finding 1: any HSM refusal on a sign call ends the node

The code path, at powpeg-node `b6df54a`:

- `ECDSAHSMSigner.invokeWithVersionRetry` (lines 153 to 169) notifies its listeners on any HSM client exception except a version change, then throws.
- `FedNodeRunner.run` (lines 150 to 152) registers a listener that calls `shutdown()`.
- `FedNodeRunner.shutdown` (lines 379 to 386) runs the teardown and calls `System.exit(-1)`.
- `BtcReleaseClient.processReleases` (lines 329 to 332) sorts the peg-outs ready to sign, newest first, and signs only the first. A failed peg-out is never removed or skipped.

What the tests showed:

| Test | Result |
| --- | --- |
| The real `FedNodeRunner.run()`, with only the HSM client replaced by one that throws the refusal | Teardown ran, process exited with 255. With a client that signs, it kept running. |
| The node's real HSM client against the TCPSigner emulator, with a receipt the firmware refuses | `0x6A8B`, reported as -101, `HSMAuthException`, exit 255 |
| Same, with a valid legacy receipt and no valid block proof | Refused at the Merkle proof (`0x6A96`), exit 255 |
| Two consecutive starts with the same peg-out waiting | Exit 255 on the first best block, both times |
| Two peg-outs ready, the newer always failing (HSM client mocked) | The older was never signed in six rounds |

So one peg-out that the HSM refuses would put every federation node into an exit loop, and would hold back older peg-outs, until a patched node is deployed. The node has a hard-coded skip for one old testnet peg-out (`pegoutIsUnprocessable`), which suggests this has been met before.

Claude found no way to create such a peg-out on mainnet today. The nearest case is typed transactions: the released firmware (5.6.3) refuses a type 2 receipt, and the unreleased 6.0.0 accepts it.

## Finding 2: frame transactions and the refund path

This matters only if frame transactions are ever activated.

1. `registerBtcTransaction` has been callable by anyone since RSKIP-199.
2. When the registered peg-in is rejected with a refund, the Bridge creates the refund peg-out at once and stores the calling transaction's hash as its creation hash (`BridgeSupport.java:375`).
3. The federation node fetches that transaction's receipt for the PowHSM.
4. A frame receipt is type `0x06`, has three top-level fields and nests the logs two levels deeper than a legacy receipt. Firmware 6.0.0 refuses it ("Invalid transaction type 6"), and with the type check bypassed it fails on the depth limit.

Tested in regtest on a prototype: a legacy, a type 2 and a frame transaction each created one refund peg-out, with the creation hash equal to the transaction hash.

Three changes to the Bridge would close this and two related gaps. They would sit behind the frame activation.

| Change | Why |
| --- | --- |
| Refuse `registerBtcTransaction` and the flyover registration when the calling transaction is a frame transaction | Keeps frame receipts away from the PowHSM. Legacy transactions keep working for both. |
| Reject a peg-out cleanly, with the value returned and a new reject reason, when the caller has no usable secp256k1 key | Today such a caller halts at `BridgeUtils.java:455` with no event |
| Test explicitly for a top-level caller that has code or a delegation, and reject its peg-out with the value returned | The contract test is an exact-class check for internal transactions (`BridgeUtils.java:496`), so such a caller passes as an EOA |

The longer alternative to the first change is frame-receipt support in the firmware and the node. That is needed only if frame transactions should ever be able to create peg-outs.

## Evidence and limits

- Code read at rskj master `36e3780`, powpeg-node `b6df54a`, rsk-powhsm `df55641`.
- Tests ran locally on branches named `hsm-spike` in clones of the three repositories. Nothing is pushed. The test code and logs can be shared on request.
- The firmware tests used the TCPSigner emulator built from the repository's own script, driven by its own middleware. No physical device was used.
- The two runs with the node's real HSM client used three test doubles: federation membership, stored receipt bytes, and the HSM bookkeeping client.
- Nothing ran against a real federator setup. Operational safeguards outside the code would not show up in these tests.
- No main code was changed in any repository. The frame transaction prototype is a research spike on a separate branch.

Fuller write-up: [Bridge and sender identity audit (WS8)](ws8-bridge-and-sender-identity-audit.md).
