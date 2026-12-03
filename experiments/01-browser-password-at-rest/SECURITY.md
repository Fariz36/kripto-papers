# Security and Allowed Use

This folder contains a defensive measurement harness for a course paper.

## What the code does

- Reads a browser profile that the operator created for the experiment.
- Calls the documented Windows DPAPI or NSS interface.
- Compares recovered canary credentials with a known list.
- Writes counts and timings.

## Pilot mode

`vault_audit pilot` counts recoverable rows on a profile that the author owns.
It requires `--i-own-this-profile`, writes only counts, and never writes a
username, a URL, or a password.

## What the code does not do

- It does not inject code into a browser.
- It does not bypass App-Bound Encryption.
- It does not open a network socket.
- It does not read a profile outside `$VAULT_PROBE_ROOT`.
- It refuses a Chromium profile that does not contain exactly the canary set.
- It does not write full passwords. A result records canary usernames, canary
  URLs, the first four canary password characters, and a match boolean.

## Allowed use

Use the harness only on a profile that you created, on a machine that you own,
with canary credentials. Do not run it against another person's profile.

The canary passwords in `data/` are test values. They do not unlock any real
service.

## Reporting

If you find a problem in the harness, open an issue in the repository. Do not
include a real credential or a real profile in the report.
