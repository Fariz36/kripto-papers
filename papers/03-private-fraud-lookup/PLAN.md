# Plan: Paper 3

**Title.** Private Fraud Lookup with Homomorphic Encryption: Measuring the
Cost and Privacy Limits of Keyword PIR in Apple's Open-Source Live Caller ID
Lookup

**Question.** What does keyword PIR cost at different database sizes, and what
does the server still learn?

**Claim.** Keyword PIR is practical at 100,000 records on a laptop. The cost
grows faster than the database, and the server still learns timing and address
metadata.

---

## Experiment

| Item | Choice |
|---|---|
| System | Apple `pir-service-example` + `swift-homomorphic-encryption` |
| Database | 10k and 100k synthetic phone numbers, with labels |
| Shards | 1, 4, 16 |
| Runs | 20 queries per cell |
| Machine | Linux, 8 cores, 16 GB RAM, Swift 6.1 |
| Analysis | Python: latency, size, memory, timing classifier |

The 1M cell is optional. Run it only if 100k finishes in under 10 minutes.

## Method

1. Build the Apple example on Linux.
2. Generate the synthetic database with a recorded seed.
3. Process the database and record the preprocessing time and size.
4. Start the service.
5. Run 20 queries per cell: present, absent, repeated.
6. Record client encrypt, server evaluate, client decrypt, total time, and
   bytes.
7. Train a small classifier on query timing and report the AUC.
8. Compare with a plaintext SQLite lookup and a hash-bucket lookup.

## Output

- Table I: test environment and database.
- Table II: latency and size per database size and shard count.
- Fig. 1: PIR query flow (TikZ).
- Fig. 2: latency vs database size.
- Section 4.4: privacy limits (timing, address, query rate, BFV is not
  IND-CCA).

## What we do not do

- No live service and no real phone numbers.
- No malicious-client attack.
- No claim of "zero knowledge" or "no metadata".

## Risks

- Swift 6.1 install may fail. Then port to OpenFHE and say so.
- The example service may be slow in debug mode. Always build with
  `-c release`.
- 100k preprocessing may be slow. Report the measured time, not an estimate.

## Timeline

- 5 Dec: Swift install and build.
- 7 Dec: database generator and first query.
- 9 Dec: 10k and 100k cells.
- 11 Dec: timing classifier.
- 13 Dec: figures and draft.
- 16 Dec: language pass.
- 18 Dec: final PDF.
