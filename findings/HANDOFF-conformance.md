# HANDOFF-conformance: Ethereum's EIP-8141 tests on the Rootstock prototype

Full detail: `CONFORMANCE-FINDINGS.md`. Per-case data: `timings/conformance/cases.csv`. Numbers only.

## Status
- **Done:** every test file has its table row, and every A/B difference has a kind (0 unexplained).
- **Tests:** execution-specs PR 3936 at `f6c11c6db`, the commit the task names. The PR head has since moved to
  `4391c9570` (2026-11-18), which was not used.
- **Filling:** all 456 blockchain fixtures (117 of the 127 test functions) filled first time with the repo's `fill`.
  uv 0.13.9 and Python 3.12.16 ran in a virtualenv.
- **Harness:** `ConformanceTest.java` on branch `conformance-spike`, commit `bd99ca62f` (from `receipt-spike`
  `55accaca6`). The prototype was not changed.
- **Nothing published:** no push, and nothing posted anywhere.

## Results (456 cases)
- **Classes:** A 323, B 43, C 90 (by function: 61 / 16 / 46).
- **A + B (366 run):**
  - **312 passed**, 7 of them vacuously;
  - **12 rejected by a known rule:** P256 ×11, and 64 frames over the 10M cap ×1;
  - **42 differed.**
- **Adjusted:** 21 cases, gas limits or fee fields only, re-signed with the fill tooling's own test keys. All 21 pass.
- **Encoding:** every frame transaction the harness reached decodes with the prototype's decoder, apart from the blob,
  over-64-bit and network-wrapper cases. All of them re-encode byte-identically, and signatures verify at chain ID 1.

## The 42 differences
- **Prototype bugs (21):**
  - **B1, missing opcodes:** `FRAMEDATALOAD`, `FRAMEDATACOPY`, `SIGPARAM` and `SIGDATACOPY` (0xb1, 0xb2, 0xb4, 0xb5)
    are not implemented. 12 cases differ, and 7 more pass only by accident.
  - **B2, approval not restored on call revert:** the approval context is restored only on frame failure. 2 cases.
  - **B3, default code after delegation:** default code is chosen after following an EIP-7702 delegation, instead of
    from the target's own code hash. 1 case.
  - **B4, expiry-frame constraints:** `flags == 0`, `state == 0` and "at most one" are not checked. 3 cases.
  - **B5, field limits:** `nonce < 2**64 - 1` and the fee fields `< 2**256` are not checked. 3 cases.
- **Known deviations (15):**
  - **Base fee treated as zero:** 10 cases.
  - **State-gas introspection:** the proposal is not implemented; `FRAMEPARAM` 0x09 and 0x0b and `TXPARAM` 0x0c halt.
    2 cases.
  - **One pool per frame:** the APPROVE memory-expansion "one short" cases. 3 cases.
- **Unregistered (6), base layer, not frame code:**
  - **U1, contract nonce:** a contract created by a top-level creation transaction keeps nonce 0, where EIP-161 sets
    1. 6 cases, all in `contract_deployment`.
  - **U2, call gas:** `CALL` has no EIP-150 63/64 retention. Seen in 1 class C case, where it changes a frame's status.

## Not run
- The 8 `*_transaction` twins: their blockchain twins ran.
- The 2 `get_blobs` network tests.
- Blob-carrying transactions: rejected under Dropped: blobs.
- Fork activation and the block-level 100× gas price rule: not modelled by the harness.

## Rerun
`timings/conformance/harness/run.sh`. It needs the podman container `conf-jdk` (stopped; `podman start conf-jdk`) (`eclipse-temurin:17-jdk` arm64)
with `EIP-8141-on-rsk` mounted at the same path. The fixtures are not in git; their checksums are in
`fixtures-sha256.txt`.
