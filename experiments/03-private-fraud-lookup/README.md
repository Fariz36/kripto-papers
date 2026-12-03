# Experiment 3: Private Fraud Lookup

Status: not started.

## What it does

Builds the Apple PIR example on Linux, generates a synthetic fraud database,
and measures query latency, size, memory, and timing leakage.

## Commands

```bash
make smoke   # one query on a 1,000-row database, under 60 seconds
make bench   # 10k and 100k cells, writes results/raw/
make analyze # tables and figures from results/raw/
```

## Output

- `results/raw/<size>-<shards>-<run>.json`
- `results/figures/fig2-latency.pdf`
- `results/tables/cost.csv`
- `results/privacy/timing-auc.json`

See `../../papers/03-private-fraud-lookup/PLAN.md` for the matrix.
