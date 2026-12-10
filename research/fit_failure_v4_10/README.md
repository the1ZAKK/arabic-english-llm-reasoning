# Read the existing v4.9.2 load failure — no model operations

The actual closed laptop fit consumed two reservations: tokenizer loading
succeeded, then base loading failed. Its generic Transformers `OSError` does
not establish corruption, TensorFlow format, insufficient memory or a specific
repair. The frozen worker recorded only exception type and text. This small
read-only tool searches the existing log, operation outcome and denial records
for additional evidence before proposing another load.

Download `inspect_arabicprm_fit_failure_windows_v4_10.cmd` from the tested pinned
commit, save it as a `.cmd` file and double-click it as your normal Windows
user. Its full-file SHA256 is in the adjacent `.cmd.sha256` file. The launcher
also verifies both embedded PowerShell and Python package hashes before use.
It needs an existing Python 3.11+ and downloads or installs nothing.

Launcher SHA256:
`54b4d2b78a9243b43731634c449e5acc428fb9dcbc81e4e5b010f0a27a8d99a9`.

The tool verifies the original source capsule and reuses the actual frozen
plan, approval, claim and ledger validators. It binds the failed plan
`bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5`
and model-running release
`27ff7bfc1b1b61288d740dca2d0e1c210015921904de4250faed6fd876d33f88`.
It checks both recorded installed-source identities, the two spent reservations
and protected previous histories. Input snapshots must match before and after
inspection. The tool reads logs and metadata, not model tensors or packages.

A new private folder is created under
`%LOCALAPPDATA%\ArabicPRM\fit-retained-error-review-v4-10\reports\`.
It opens automatically. Share **only its new `share_status.json`**; keep
`report_private.json`, original logs, approvals and local paths private.

Possible results:

- `retained_loader_signals_found_needs_review`: an additional error marker,
  traceback type, denial or exception graph exists. A reported marker is evidence
  to inspect, not an automatic root-cause diagnosis.
- `underlying_exception_not_retained_in_available_artifacts`: the available
  records do not expose the original exception. The generic TensorFlow hint
  remains non-diagnostic.
- `retained_evidence_unavailable_or_invalid`: required local evidence or its
  integrity check failed. Preserve the report; no fit was retried.

All results retain zero new model operations, no new allowance and no reopened
claim. The five unused positions in the closed seven-operation plan cannot be
resumed. The 96-generation/240-scoring experiment remains unexecuted and
unauthorized.

## Engineering verification

The full local offline suite passed **1,047 tests**, including fifteen focused
error-evidence tests. Synthetic tests use the actual frozen controller to create and close toy claims,
then the actual validators to inspect them. Corrupt ledgers, changed claims,
changed counters, concurrent edits and source tampering stop inspection. Native
PowerShell 5.1 tests check both payload hashes, tamper rejection and the early
CI boundary. These are software checks, not model-fit or scoring observations.

An unused `observe_one_authorized_load` helper is also tested: it records a
bounded private cause/context graph, including suppressed context, and re-raises
the same exception after exactly one callback. It refuses closed-history paths
and never overwrites an existing capture. **No execution path in this release
calls it.** Using it in a future model loader requires a separately versioned
release and new, concrete authorization. Nothing here weakens `weights_only`,
process or network guards, changes installed packages or guesses a checkpoint
format from an outer error message.
