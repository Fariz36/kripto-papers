# Figure Brief: Measurement Path (Fig. 1)

## Message

A file-copy adversary can read the profile and call the protection layer, but
the harness measures only the canary profile that it created.

## Audience

A reader who knows what a browser profile is and has taken one cryptography
course. No Windows internals are assumed.

## Components

- Browser profile: `Login Data`, `Local State`, `key4.db`, `logins.json`.
- Protection layer: DPAPI, ABE service, NSS key database.
- Defensive harness: inspect, recover, verify.
- Evidence: raw JSON and timing.
- Same-user adversary: no administrator rights.

## Flow

1. The adversary reads profile files.
2. The adversary calls the protection API.
3. The profile sends ciphertext to the protection layer.
4. The protection layer returns a key to the harness.
5. The harness writes the result to the evidence store.

## Reference style

A horizontal flow with four stages, in the style of a systems measurement
paper. Blue for the client side, orange for the protection layer, green for the
harness, neutral gray for evidence. Okabe-Ito palette. Rounded boxes, thin
arrows, labels in 7 to 8 pt.

## What to leave out

- The internal SQLite schema.
- The malware command-and-control channel.
- The ABE key hierarchy.
- Any code or API signature.

## Critique

- The first render put "key or plaintext" on top of the protection box. The
  label is now "key".
- The figure works in grayscale because the stages also differ by position and
  border style.
- The caption states what the figure shows. The body text states why it
  matters.
