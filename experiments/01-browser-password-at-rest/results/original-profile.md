# Original profile run on one author-owned Edge profile

Counts only. No usernames, URLs, or passwords are recorded.

| State | v20 rows | v10 rows | Empty | Recovered | Error |
|---|---:|---:|---:|---:|---|
| ABE on, initial | 96 | 0 | 6 | 0 of 96 | blocked_by_abe |
| ABE off | 0 | 96 | 6 | 96 of 96 | none |
| ABE on, after restore | 93 | 3 | 6 | 0 of 96 | blocked_by_abe |

- Edge 158.0.4370.45, Windows 11 build 26300.
- The initial inspection was taken before the policy change.
- The ABE-off run is `original-edge-abe-off.json`.
- The after-restore run is `original-edge-abe-on.json`.
- The three v10 rows that remained after restore show that ABE is not
  retroactive. The harness did not decrypt them because the profile was mixed.
