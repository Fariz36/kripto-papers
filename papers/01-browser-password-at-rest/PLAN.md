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

Our harness measures T1. T2 is covered by a case study of published malware
analyses. We do not run LummaC2.

## Experiment

| Item | Choice |
|---|---|
| Browsers | Chrome (ABE), Chromium 126 (no ABE), Firefox |
| Firefox mode | no Primary Password, Primary Password |
| Credentials | 20 canary logins per profile |
| Runs | 3 fresh profiles per cell |
| Machine | Windows 11 VM, 8 GB RAM, 4 cores |
| Timer | Python `time.perf_counter()` around each step |

The minimum matrix is 3 browsers x 2 conditions x 3 runs = 18 runs.

## Method

1. Snapshot a clean Windows VM.
2. Install one browser and create a fresh profile.
3. Import 20 canary logins from a local test page.
4. Close the browser.
5. Run the harness: `inspect`, then `recover`, then `verify`.
6. Record success, time to first credential, time to all credentials, and the
   number of files read.
7. Restore the snapshot and repeat.

The harness only opens the profile it created. It has no network code.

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

Output: Table III compares the techniques and the privilege they need. The
analysis states the lesson: ABE changes the attack from file copy to code
injection or memory scraping. It does not remove the risk.

## Output

- Table I: test environment.
- Table II: recovery matrix from our runs.
- Table III: published ABE bypasses.
- Fig. 1: measurement path (TikZ).
- Section 4.4: limitations (one Windows build, documented APIs only, no
  malware execution).

## What we do not do

- No real accounts and no live malware.
- No claim that we reproduced LummaC2.
- No claim that ABE is useless. It blocks T1.
- No claim about a browser version we did not test.

## Risks

- ABE may not run in the VM. If so, report the pre-ABE result and say that ABE
  is untested in our harness. The case study still stands.
- Firefox may need a display for the Primary Password prompt. If so, test it
  manually and record the result.

## Timeline

- 5 Dec: harness and canary generator.
- 7 Dec: Chrome and Chromium runs.
- 9 Dec: Firefox runs.
- 11 Dec: tables and figure.
- 13 Dec: full draft.
- 16 Dec: language pass.
- 18 Dec: final PDF.
