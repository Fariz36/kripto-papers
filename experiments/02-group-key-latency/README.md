# Experiment 2: Group Key Latency

Status: not started.

## What it does

Runs Sender Keys, MLS, and a PQ-hybrid MLS prototype over one transport
interface. The link model applies delay, bandwidth, and loss.

## Commands

```bash
make smoke   # two members, LAN, under 60 seconds
make bench   # full matrix, writes results/raw/
make analyze # tables and figures from results/raw/
```

## Output

- `results/raw/<protocol>-<size>-<link>-<run>.json`
- `results/figures/fig2-latency.pdf`
- `results/tables/setup.csv`

See `../../papers/02-group-key-latency/PLAN.md` for the matrix.
