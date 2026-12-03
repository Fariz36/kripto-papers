# Design: Paper 1 Experiment

Status: done, 3 December 2026.

This document records the experiment that the paper reports.

---

## 1. Claim

ABE blocks the file-copy path for v20 rows. It does not stop a same-user
injector, and it does not re-encrypt old v10 rows. ABE raises the cost. It does
not stop a same-user injector.

## 2. Adversaries

| Adversary | Capability | Evidence |
|---|---|---|
| T1, file copy | Reads profile files and calls DPAPI as the user | Measured |
| T2, same-user injector | Writes into Edge or reads its memory | Published analyses |

The harness measures T1. It does not run malware.

## 3. ABE on and off

The Edge policy is:

```text
HKLM\Software\Policies\Microsoft\Edge\ApplicationBoundEncryptionEnabled
```

A value of 0 disables ABE. A value of 1 or an unset value enables it. The
policy needs a restart. It is not retroactive: in the original profile, 3 rows stayed
`v10` after ABE was restored.

The helper is `scripts/abe_policy.ps1 -Browser edge -State on|off|query`.

## 4. Profiles

**Original profile.** The author's Edge profile. It has 102 rows: 96 with a password and 6
empty. The initial inspection with ABE on shows 96 `v20` and 0 `v10`.

**Canary.** A fresh Edge profile with 20 test logins. Each login has a random
20-character password, a username from `canary01` to `canary20`, and the URL
`http://127.0.0.1:8000/`.

The canary profile is created after sync, sign-in, and saved-password import
are disabled by policy. The helper is `scripts/edge_test_mode.ps1`.

## 5. Procedure

1. With ABE on, run `inspect` on the original profile.
2. Set ABE off. Restart Edge. Copy the original profile to `profiles/`.
3. Run the count-only mode on the copy. Record recovered, empty, and failed rows.
4. Set ABE on. Restart Edge. Run `inspect` on the original profile again.
5. With ABE off, create the canary profile. Import

```text
data/canary-chrome.csv
```

6. Run `inspect` and `recover` on the canary profile.
7. Restore the ABE policy and the Edge test mode.

## 6. Results

| State | v20 | v10 | Empty | Recovered | Error |
|---|---:|---:|---:|---:|---|
| Original, ABE on, initial | 96 | 0 | 6 | 0 of 96 | `blocked_by_abe` |
| Original, ABE off | 0 | 96 | 6 | 96 of 96 | none |
| Original, ABE on, after restore | 93 | 3 | 6 | 0 of 96 | `blocked_by_abe` |
| Canary, ABE off | 0 | 20 | 0 | 20 of 20 | none |

The canary run takes 0.239 s and reads 82,043 bytes.

## 7. Harness

```text
src/vault_audit/
├── canary.py     # generate and load canaries
├── guard.py      # keep every path inside profiles/
├── dpapi.py      # Windows DPAPI wrapper
├── chromium.py   # inspect, recover, count-only mode
├── firefox.py    # NSS support, not used in the paper
├── runner.py     # one run, one JSON result
├── report.py     # raw JSON -> CSV and figure
└── __main__.py   # CLI
```

The Chromium `recover` path:

1. Reads `Local State` and `Login Data`.
2. Checks that the profile contains exactly the 20 canary usernames.
3. Unwraps the DPAPI key.
4. Decrypts `v10` and `v11` rows.
5. Compares each password with the canary list in memory.
6. Records the username, URL, first four password characters, and a match
   boolean. It never writes a full password.

## 8. Safety

- The guard rejects a profile outside `profiles/`.
- The canary guard rejects a profile that does not contain exactly the canary
  set.
- The harness has no network code.
- The harness does not inject into a browser.
- The paper reports aggregate counts for the original profile.
- The original profile and the plaintext recovery CSV are not in the repository.

## 9. Limitations

- One author-owned Edge profile, one Windows build, one Edge version.
- One run per profile. The operation is deterministic for a fixed profile.
- The canary control has 20 rows.
- No canary ABE-on cell. The original profile's 96 v20 rows provide the ABE-on evidence.
- T2 is cited, not measured.

## 10. Paper mapping

| Paper item | Source |
|---|---|
| Table I, environment | This document and the run log |
| Table II, original profile | `results/original-edge-abe-off.json`, `results/original-edge-abe-on.json`, `results/original-profile.md` |
| Table III, canary | `results/raw/edge-canary-off-1.json` |
| Table IV, published bypasses | Literature |
| Fig. 1, measurement path | TikZ |
| Fig. 2, browser entries | `results/saved-password-canary.png` |
| Fig. 3, recovery report | `results/password_recovered_using_script.png` |
| Section IV | All of the above |
