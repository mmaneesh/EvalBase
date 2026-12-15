# Datasets and privacy

<!-- SKELETON: carried-over notes only. Real-first sourcing, the case mix, versioning and the PII scan are written in week 1. -->

## Synthetic cases

Use synthetic cases only to fill named gaps, and tag them synthetic. Vary one dimension at a time (topic, length,
phrasing, difficulty) and keep a tag per dimension. Review a sample by hand: synthetic sets that are all easy inflate
pass rates.

## Versioning

Record the SHA-256 hash of the dataset file with every run. Never edit an expected answer to make a case pass.

To write in week 1: should-act and should-not cases, the normal / edge / attack mix, retire instead of delete,
masking by default, the PII scan that stops on a match, and asking before data goes to an outside model.
