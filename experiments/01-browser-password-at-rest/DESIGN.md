# Design: Paper 1 Experiment

Status: implementation, 3 December 2026.

This document fixes the experiment before any run. If a choice changes, change
this file first.

---

## 1. What the experiment tests

The paper separates two adversaries.

| Adversary | Capability | Measured or cited |
|---|---|---|
| T1, file copy | Reads profile files and calls DPAPI as the user | Measured |
| T2, same-user injector | Writes into Chrome or reads its memory | Cited from published analyses |

The experiment measures T1. It also measures ABE as a defense: the same Chrome
version with ABE on and ABE off. It does **not** implement an ABE bypass. The
T2 evidence comes from LummaC2, Remus, and Unit 42, as cited in the paper.

The claim under test:

> ABE blocks the file-copy path. It does not stop a same-user process that can
> inject into Chrome or read its memory. ABE raises the cost. It is not a
> boundary.

## 2. Why ABE on and ABE off

Comparing Chrome 126 with current Chrome confounds the ABE change with every
other change in the browser. Chrome has an enterprise policy that disables ABE
on the same version:

```text
HKLM\Software\Policies\Google\Chrome\ApplicationBoundEncryptionEnabled = 0
```

The policy is not retroactive. Create the ABE-off profile after setting the
policy. Restore the policy after the ABE-off cell.

Sequence:

1. Policy unset. Create `chrome-abe-on`, import 20 canaries. Run 5 recoveries.
2. Set policy to `0`. Restart Chrome. Create `chrome-abe-off`, import 20
   canaries. Run 5 recoveries.
3. Set policy to `1` or delete the value. Verify with `reg query`.

The ABE-off step weakens Chrome for all users on the machine for the length of
that cell. The operator restores the policy immediately after. The experiment
log records the policy state before and after each cell.

## 3. Testbed

Preferred: a dedicated local Windows user `pwtest` on the host. It has a
separate DPAPI master key, a separate `%LOCALAPPDATA%`, and separate browser
profiles. The harness cannot read the main user's DPAPI secrets.

Alternative: a Windows 11 virtual machine. Use it if the host policy change is
not acceptable, or if the operator wants a disposable machine. The same
instructions apply inside the VM.

The experiment folder is copied to `C:\kripto-p1`. The `pwtest` user owns that
folder. The main repository is not modified by the run.

## 4. Matrix

| Cell | Browser | ABE or PP | Expected T1 result |
|---|---|---|---|
| `chrome-abe-on` | Chrome stable | ABE on | 0/20, blocked |
| `chrome-abe-off` | Chrome stable | ABE off by policy | 20/20, recovered |
| `firefox-no-pp` | Firefox stable | no Primary Password | 20/20, recovered |
| `firefox-pp` | Firefox stable | Primary Password set | 0/20, blocked |

Five runs per cell. Each run uses 20 canary logins.

If Chrome still writes `v10` passwords with ABE on, the ABE cell is invalid for
passwords. Record that result and stop. Do not change the claim to fit the
data. In that case, the paper reports that ABE covered cookies but not
passwords on the tested version.

## 5. Canary credentials

- 20 usernames: `canary01` to `canary20`.
- 20 random 20-character passwords from a recorded seed.
- URL: `http://127.0.0.1:8000/`.
- Files:
  - `canary-chrome.csv`: `name,url,username,password`
  - `canary-firefox.csv`: `url,username,password`
  - `canary.json`: the verification list.
- No real account and no real password.

## 6. Harness

```text
src/vault_audit/
├── canary.py     # generate and load canaries
├── guard.py      # keep every path inside profiles/
├── dpapi.py      # Windows DPAPI wrapper
├── chromium.py   # inspect, v10 decrypt, v20 block
├── firefox.py    # NSS inspect and decrypt
├── runner.py     # one run, one JSON result
├── report.py     # raw JSON -> CSV and figure
└── __main__.py   # CLI
```

The Chromium path:

1. Read `Local State`.
2. Detect `os_crypt.encrypted_key` and `os_crypt.app_bound_encrypted_key`.
3. Read `Login Data` from a temporary copy.
4. If rows are `v10`, unwrap the DPAPI key and decrypt with AES-256-GCM.
5. If rows are `v20`, stop and report `blocked_by_abe`.

The Firefox path:

1. Load `nss3.dll` from the Firefox install directory.
2. Call `NSS_Init` on the profile.
3. Call `PK11_CheckUserPassword` with an empty password.
4. If the check fails, report `blocked_by_primary_password`.
5. Otherwise call `PK11SDR_Decrypt` on each base64 value in `logins.json`.

The harness never writes a recovered plaintext password to a result file. It
compares in memory and writes only the match count.

## 7. Metrics

- `success`: matched credentials out of 20.
- `first_s`: seconds from the start of the recovery to the first match.
- `all_s`: seconds to finish the row loop.
- `files_read`: names of the files opened.
- `bytes_read`: total size of those files.
- `error`: `blocked_by_abe`, `blocked_by_primary_password`, or a code.
- `browser_version`, `os_build`, `policy_state`, `run`, `timestamp`.
- `rows`: for each decrypted row, the username, origin URL, first four
  password characters, and a match boolean. Full passwords are never written.

Report the median and the range over five runs. Do not report a p-value. The
sample is a case study, not a population estimate.

## 8. Pilot on an owned profile

The controlled matrix uses canaries. A separate pilot can count recoverable
rows on a profile that the author owns. The command is:

```bash
python -m vault_audit pilot --browser edge --profile <path> \
  --i-own-this-profile --out results/pilot.json
```

The pilot decrypts `v10` and `v11` rows and writes only counts: recovered,
empty, failed, and unsupported. It never writes a username, a URL, or a
password. It refuses an ABE profile with `blocked_by_abe`, and it refuses to
run without the ownership flag.

## 9. Safety

- The harness only opens a profile under `profiles/`.
- The guard rejects `..`, symlinks, and absolute paths outside the root.
- Before decrypting, the Chromium path checks that the profile contains exactly
  the 20 canary usernames. If it contains a missing or an extra username, it
  returns `profile_not_canary` without calling DPAPI.
- The harness has no network code.
- The repository contains no ABE bypass.
- The experiment uses canary credentials only.
- The operator restores the ABE policy after the ABE-off cell.
- The operator deletes the `pwtest` user and `C:\kripto-p1` after the run, or
  keeps them for reproduction with a note.

## 9. Limitations

- One Windows build, one Chrome version, one Firefox version.
- A separate local user shares the kernel with the host. It is not a VM.
- Five runs per cell. The result is a case study.
- The T2 evidence is from published analyses, not from our run.
- The canary profile has 20 entries. A real profile may differ.

## 10. Paper mapping

| Paper item | Source |
|---|---|
| Table II, T1 recovery matrix | `results/processed/recovery.csv` |
| Table III, published T2 bypasses | Literature, already drafted |
| Table IV, defense cost | `results/processed/recovery.csv` |
| Fig. 1, measurement path | TikZ, already drafted |
| Fig. 2, time to first credential | Optional, `results/figures/recovery.pdf` |
| Section IV analysis | This design and the raw JSON |
