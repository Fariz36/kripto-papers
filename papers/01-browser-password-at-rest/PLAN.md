# Plan: Paper 1

**Title.** A Case Study on the Limits of Encryption at Rest for Browser-Stored
Passwords against Infostealer Malware

**Question.** Can a program that runs as the logged-in user recover saved
browser passwords, and does App-Bound Encryption (ABE) stop it?

**Claim.** Encryption at rest does not stop an infostealer in the user's
session. ABE blocks the simple file-copy path, but published analyses show
that LummaC2 and other families bypass it through process injection or memory
scraping. ABE raises the cost. It is not sufficient.

---

## Two adversaries

| Adversary | Capability | Does ABE stop it? |
|---|---|---|
| T1: file copy | Reads profile files, calls DPAPI as the user | Yes, for v20 data |
| T2: same-user injector | Injects into Chrome or reads its memory | No, per published analyses |

The harness measures T1. T2 is covered by a case study of published malware
analyses. We do not run LummaC2.

## Experiment

| Item | Choice |
|---|---|
| Browser | Chrome stable, with ABE on and off |
| ABE off | `ApplicationBoundEncryptionEnabled = 0` policy, fresh profile |
| Browser | Firefox stable, with and without a Primary Password |
| Credentials | 20 canary logins per profile |
| Runs | 5 fresh profiles per cell |
| Machine | Windows 11, dedicated local user `pwtest` |
| Timer | Python `time.perf_counter()` inside the harness |

Four cells, five runs each, 20 runs total.

## Method

1. Create the `pwtest` user. Install Chrome and Firefox.
2. With ABE on, create the `chrome-abe-on` profile. Import 20 canaries.
3. Run `inspect`. It must show `v20` rows. Run five recoveries.
4. Set the ABE policy to `0`. Restart Chrome. Create `chrome-abe-off`.
5. Run `inspect`. It must show `v10` rows. Run five recoveries.
6. Restore the ABE policy to `1`.
7. Create `firefox-no-pp`. Import 20 canaries. Run five recoveries.
8. Set a Primary Password. Run five recoveries.
9. Summarize with `scripts/analyze.py`.

The harness only opens the profile it created. It has no network code and no
ABE bypass.

## Case study: LummaC2 and ABE

Use published analyses, not live malware:

- BleepingComputer (Sept 2024): independent researchers confirmed LummaC2 on
  Chrome 129.
- Elastic Security Labs (Oct 2024): Lumma spawns Chrome, scans `chrome.dll`
  for `CookieMonster`, and reads decrypted cookies from memory. Confirmed on
  Chrome 130.0.6723.70.
- Gen Digital (Mar and Apr 2026): Lumma/Remus injects shellcode, finds
  `v20_master_key` in memory, and calls `CryptUnprotectMemory` from inside the
  browser. SYSTEM token impersonation is the fallback.
- Unit 42 (June 2025): a low-privileged padding oracle against the elevation
  service decrypts the outer DPAPI layer (CVE-2025-34091, about 16 hours).

Output: Table III compares the techniques. The analysis states the lesson: ABE
changes the attack from file copy to code injection or memory scraping. It does
not remove the risk.

## Output

- Table I: test environment.
- Table II: recovery matrix from our runs.
- Table III: published ABE bypasses.
- Table IV: cost of ABE and Primary Password for T1.
- Fig. 1: measurement path (TikZ).
- Section 4.4: limitations (one Windows build, documented APIs only, no
  malware execution).

## What we do not do

- No real accounts and no live malware.
- No claim that we reproduced LummaC2.
- No claim that ABE is useless. It blocks T1.
- No claim about a browser version we did not test.

## Risks

- Chrome may store passwords as `v10` even with ABE on. If `inspect` shows
  `v20_rows: 0`, record the result and stop. Do not change the claim.
- The ABE policy may not apply. Check with `reg query` and a fresh profile.
- Firefox may need a display for the Primary Password prompt. Use the normal
  desktop session.
- Windows Defender may flag the harness. Add a VM or test-user exclusion.

## Timeline

- 5 Dec: harness and canary generator.
- 7 Dec: Chrome ABE-on and ABE-off runs.
- 9 Dec: Firefox runs.
- 11 Dec: tables and figure.
- 13 Dec: full draft.
- 16 Dec: language pass.
- 18 Dec: final PDF.
