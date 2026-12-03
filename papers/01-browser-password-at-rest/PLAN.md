# Plan: Paper 1

**Title.** A Case Study on the Limits of Encryption at Rest for Browser-Stored
Passwords against Infostealer Malware

**Question.** Does App-Bound Encryption (ABE) stop a file-copy adversary on
Edge, and what remains after ABE?

**Claim.** ABE blocks the file-copy path for v20 rows. It does not stop a
same-user injector, and it does not re-encrypt old v10 rows. ABE raises the
cost. It does not stop a same-user injector.

---

## Two adversaries

| Adversary | Capability | Evidence |
|---|---|---|
| T1: file copy | Reads profile files, calls DPAPI as the user | Measured |
| T2: same-user injector | Injects into Edge or reads its memory | Published analyses |

The harness measures T1. T2 comes from LummaC2, Remus, and the Unit 42
padding oracle. We do not run malware.

## Data

| Item | Value |
|---|---|
| Original profile | Author's Edge profile, 102 rows: 96 with a password, 6 empty |
| Canary profile | 20 rows, 20-character passwords, `127.0.0.1:8000` |
| ABE on, initial | 96 v20, 0 v10, 6 empty |
| ABE off | 0 v20, 96 v10, 96/96 recovered |
| ABE on, after restore | 93 v20, 3 v10, 6 empty |
| Canary, ABE off | 20/20 recovered, 0 failed, 0.239 s |

## Method

1. Inspect the original profile with ABE on. Record the v20 and v10 counts.
2. Set the Edge policy `ApplicationBoundEncryptionEnabled` to 0. Restart Edge.
3. Copy the original profile to the test directory. Run the count-only recovery.
4. Set the policy to 1. Restart Edge. Inspect the original profile again.
5. With ABE off, create a fresh canary profile. Import the 20 canaries.
6. Run `inspect` and `recover` on the canary profile.
7. Restore the policy and the Edge test mode.

## Case study: LummaC2 and ABE

Use published analyses, not live malware:

- BleepingComputer (Sept 2024): independent researchers confirmed LummaC2 on
  Chrome 129.
- Elastic Security Labs (Oct 2024): Lumma spawns Chrome, scans `chrome.dll`
  for `CookieMonster`, and reads decrypted cookies from memory. Confirmed on
  Chrome 130.0.6723.70.
- Gen Digital (2026): Lumma/Remus injects shellcode, finds `v20_master_key` in
  memory, and calls `CryptUnprotectMemory` from inside the browser.
- Unit 42 (2025): a low-privileged padding oracle against the elevation
  service decrypts the outer DPAPI layer (CVE-2025-34091, about 16 hours).

## Output

- Table I: test environment.
- Table II: original-profile counts before and after the policy change.
- Table III: canary control.
- Table IV: published ABE bypasses.
- Fig. 1: measurement path.
- Fig. 2: canary entries in Edge.
- Fig. 3: canary recovery report.
- Section IV: analysis, implications, limitations, reproducibility.

## What we do not do

- No real credentials in the paper or the repository.
- No live malware.
- No claim that we reproduced LummaC2.
- No claim that ABE is useless. It blocks T1 for v20 rows.
- No claim about a browser version we did not test.

## Risks

- The case study is one profile and one Windows build.
- The canary profile has 20 rows. It is a control, not a population.
- The ABE policy is machine-wide. Restore it after the run.
- A mixed profile is blocked by the harness. The 3 v10 rows after restore are
  counted, not decrypted.

## Status

The original-profile run and the canary control are done. The paper is a
7-page draft plus a statement page.
