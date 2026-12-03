# Experiment 1: Browser Password Stores

Status: not started.

## What it does

Creates a canary browser profile, runs a defensive recovery harness against
it, and records how long the recovery takes.

## Safety

- Windows 11 virtual machine only.
- Canary credentials only. No real account.
- The harness opens only the profile that it created.
- No network code.

## Commands

```bash
make smoke   # one profile, one credential, under 60 seconds
make bench   # full matrix, writes results/raw/
make analyze # tables and figures from results/raw/
```

## Output

- `results/raw/<browser>-<run>.json`
- `results/figures/fig1-path.pdf`
- `results/tables/recovery.csv`

See `../../papers/01-browser-password-at-rest/PLAN.md` for the matrix.
