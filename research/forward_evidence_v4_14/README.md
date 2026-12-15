# Retained v4.13 evidence — no new execution

The approved runtime remains exactly v4.13 plan `19766cc8db1b1bc2b3dbeec787c1adc42220ea77f77ba7bd1597bc4b7b4cda93`
and release `7d53e180418321472b9f32c2b1bbe94369c2163d14251122229dd290a01f39e0`.
Its actual three-reservation failed claim stays closed. This folder contains a
separate, read-only evidence consumer; it is not a new model release or budget.

Paste the whole `extract_retained_forward_v4_13.ps1` block into ordinary Windows
PowerShell. It requires no Python/environment activation, download or model.
Copy only its JSON output back into chat. It reads the four retained detailed
files through the closed claim and outputs strictly whitelisted statistics;
it never prints paths or raw tensors and verifies the input hashes afterward.
No files are created or modified. Stop on a fixed validation error, preserve all
records, and do not rerun a model.

The earliest observed nonfinite module input is not a proven root cause.
Use module roles and surrounding values, separate expected mask sentinels from
invalid activations, and inspect the restored head and NF4 buffers independently.
[Interpretation and conditional repair decisions](../FORWARD_RETAINED_EVIDENCE_V4_14.md).
