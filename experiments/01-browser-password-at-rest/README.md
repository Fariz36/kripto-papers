# Experiment 1: Browser Password Stores

Status: harness implemented. Windows runs not started.

This folder measures how quickly a file-copy adversary recovers saved browser
passwords. It also measures whether App-Bound Encryption (ABE) blocks that
path. It does **not** implement an ABE bypass. The published T2 evidence is
cited in the paper.

Read `DESIGN.md` first. The Windows steps are in `WINDOWS.md`.

## Scope

| Path | Measured? |
|---|---|
| Chromium `v10` (DPAPI + AES-256-GCM) | Yes |
| Chromium `v20` (ABE) | Yes, as blocked |
| Firefox NSS, no Primary Password | Yes |
| Firefox NSS, Primary Password | Yes, as blocked |
| ABE injection or memory bypass | No, cited |

## Layout

```text
.
├── DESIGN.md              # fixed experiment design
├── WINDOWS.md             # step-by-step Windows setup
├── src/vault_audit/       # harness
├── scripts/               # setup, matrix, analysis
├── tests/                 # Linux tests and Windows DPAPI test
├── data/                  # canary CSV and JSON
├── matrices/windows.json  # four cells, five runs each
└── results/               # raw JSON, tables, figures
```

## Quick start on Linux

Linux can run the unit tests and the synthetic v10 check. It cannot run DPAPI
or NSS. The Windows steps are in `WINDOWS.md`.

```bash
make setup
make smoke
```

`make smoke` runs the tests, decrypts a synthetic `v10` blob, and writes the
canary files.

## Commands

```bash
python -m vault_audit canary --out data --seed 20261203
python -m vault_audit inspect --browser chrome --profile profiles/chrome-abe-on
python -m vault_audit recover --browser chrome --profile profiles/chrome-abe-on \
  --canary data/canary.json --out results/raw/chrome-abe-on-1.json
python -m vault_audit report --raw results/raw --out results/processed

# Count-only pilot on a profile you own. No usernames or passwords are written.
python -m vault_audit pilot --browser edge --profile profiles/edge-abe-off \
  --i-own-this-profile --out results/pilot.json
```

On Windows, use `.venv\Scripts\python.exe` instead of `python`.

## Matrix

| Cell | Browser | State | Expected |
|---|---|---|---|
| `chrome-abe-on` | Chrome | ABE on | 0/20, `blocked_by_abe` |
| `chrome-abe-off` | Chrome | ABE off by policy | 20/20 |
| `firefox-no-pp` | Firefox | no Primary Password | 20/20 |
| `firefox-pp` | Firefox | Primary Password | 0/20, `blocked_by_primary_password` |

Five runs per cell. A result file contains counts, timings, and one row per
canary with its username, URL, first four password characters, and a match
boolean. It never contains a full password.

## Safety

- The guard refuses any profile outside `$VAULT_PROBE_ROOT` (default
  `profiles/`).
- The harness has no network code.
- The harness does not inject into a browser.
- Only canary credentials are used.
- The ABE-off policy is machine-wide. Restore it after the cell.

## Expected output

`results/processed/recovery.csv` feeds Table II and Table IV of the paper.
`results/figures/recovery.pdf` is the optional bar chart.
