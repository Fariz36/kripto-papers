# Results

## Valid

- `raw/edge-canary-off-1.json`: 20 of 20 canary rows matched with ABE off.
  It contains per-row canary usernames, URLs, first four password characters,
  and a match boolean. It contains no full passwords.
- `pilot-edge-abe-off.json`: count-only pilot, 96 of 96 non-empty rows
  recovered with ABE off.
- `pilot-edge-abe-on.json`: count-only pilot after restoring ABE, 93 v20 and
  3 v10 rows.
- `pilot.md`: the pilot timeline and counts.

## Not evidence

Old runs against a real profile are not part of the paper. The plaintext CSV
from the local recovery helper was deleted. The helper scripts are gitignored.
