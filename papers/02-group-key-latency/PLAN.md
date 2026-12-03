# Plan: Paper 2

**Title.** Measuring Group Key Establishment Latency for End-to-End Encrypted
Calls over Narrowband Links, from Sender Keys to Post-Quantum MLS

**Question.** On a slow link, which cost dominates group key setup: the
cryptography, the number of round trips, or the message size?

**Claim.** Round trips dominate on narrowband links. A post-quantum hybrid
adds a bounded cost that is smaller than one extra round trip at the tested
group sizes.

---

## Experiment

| Item | Choice |
|---|---|
| Protocols | Sender Keys, MLS, PQ-hybrid MLS prototype |
| Group size | 2, 8, 32, 64 |
| Links | LAN, EDGE, NB-IoT |
| Runs | 20 per cell |
| Implementation | Python harness, OpenMLS for MLS, liboqs or `ml-kem` for ML-KEM |
| Transport | Local UDP with a delay and loss model |

Minimum matrix: 3 protocols x 4 sizes x 3 links x 20 runs = 720 sessions.
Drop the 64-member NB-IoT cell if it takes too long.

## Method

1. Implement Sender Keys with X25519 and HKDF-SHA256.
2. Implement MLS with OpenMLS.
3. Add ML-KEM-768 to the MLS Welcome message and label it a prototype.
4. Put all three behind one transport interface.
5. Apply the link model: delay, bandwidth, loss.
6. Record setup time, bytes, and round trips.
7. Validate the link model against `tc netem` on one cell.

## Output

- Table I: link profiles.
- Table II: setup time and bytes per protocol and group size.
- Fig. 1: protocol flow (TikZ).
- Fig. 2: latency vs group size for the NB-IoT link.
- Section 4.4: limitations (clean-room Sender Keys, prototype PQ, one CPU).

## What we do not do

- No real calls or messaging accounts.
- No phone measurement. Phone cost stays an estimate.
- No claim that the prototype is standard MLS.

## Risks

- OpenMLS PQ support may be missing. Then keep the standalone hybrid
  handshake and say so.
- The link model may differ from `tc netem`. Report the difference.
- Rust build time may be long. Start the build on day one.

## Timeline

- 5 Dec: transport and Sender Keys.
- 7 Dec: OpenMLS smoke test.
- 9 Dec: PQ prototype.
- 11 Dec: full matrix.
- 13 Dec: figures and draft.
- 16 Dec: language pass.
- 18 Dec: final PDF.
