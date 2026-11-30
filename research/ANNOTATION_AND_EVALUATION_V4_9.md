# v4.9 annotation revision and actual development measurements

30 November 2026. Continuation of research commit `56402e6a473d0619476e473401aa680e074643fb`.

The original private v4.8 ZIP and all 100 source records are preserved. All eleven
uncertain primary drafts were revisited against the Arabic wording. One was
resolved: `ARMATH:260850e0510e:fold2:0906` asks the **per-person weekly cost**,
so 3475 / 5 = 695 riyals is the defined unit cost. This does not assert how the
bill was actually paid. The earlier draft unnecessarily required equal actual
payments. Its original trace and parent hash remain in the private packet.

The other ten remain explicitly uncertain. They involve operator scope,
sharing/payment assumptions, rounding or inconsistent counts, a farm/garden
referent, ambiguous work hours, and a missing unit. Arithmetic agreement with a
source equation cannot settle ambiguous wording. No invented assumption was used
to finish the panel. Their case-specific reasons remain in the private revision
worksheet. No problem text or reference equation was changed.

| Evidence | v4.8 | v4.9 |
|---|---:|---:|
| Primary AI solution traces | 100 | 100 |
| Complete primary AI drafts | 89 | 90 |
| Unresolved primary AI drafts | 11 | 10 |
| Synthetic negative controls, separate from primary solutions | 4 | 4 |
| All AI step labels | 312 | 312 |
| Correct / incorrect / uncertain AI labels | 282 / 8 / 22 | 284 / 8 / 20 |
| Exact local arithmetic checks | 103 | 104 |
| Independently human-annotated panel problems / steps | 0 / 0 | 0 / 0 |

Primary solutions have 300 labels (280 correct, 0 incorrect, 20 uncertain).
Controls have 12 labels (4 correct, 8 incorrect). All eight incorrect labels
belong to deliberately synthetic controls; they are not observed solver errors.
All 100 problems still need independent human annotation for claims requiring it.
The panel remains development-only and outside the frozen generation pool.

Original v4.8 ZIP SHA256:
`eee94a295fb85214bbc819d0ea553dfcc16548696fe6e6d2a800e1587fcd0281`.
Revised AI JSONL SHA256:
`9721f8518b8ab6d305e37d3ee55859c37053ee2eca0e7e97a360f68bad25de29`.
Private drafts are not published as a training dataset or independent human labels.

## Actual evaluation evidence

No new candidate outputs or scoring records were found in the available project
and local sanitized handoff evidence. The latest actual laptop report is the
failed v4.7.1 startup probe: process queries were blocked before model loading.
A successful v4.7.2 laptop run is not evidenced. The original fit claim stays closed.
There is no valid active authorization for the frozen 96/240 controlled experiment.

| Selector, at each K = 1, 2, 4, 8 | Observed reference problems | Accuracy |
|---|---:|---|
| First candidate | 0 / 11 | N/A |
| Majority vote | 0 / 11 | N/A |
| Uniform-random expectation | 0 / 11 | N/A |
| Base Skywork PRM | 0 / 11 | N/A |
| Adapted PRM plus saved head | 0 / 11 | N/A |
| Oracle candidate availability | 0 / 11 | N/A |

Generated candidates: **0 / 96**. Scoring cells: **0 / 240**. Authenticated new
controlled scoring runs: **0**. All 96 generation and 240 scoring observations
are missing/not attempted, rather than incorrect answers. Eleven provisional
technical references are available; the twelfth conditional case is excluded.
All selector differences are N/A. Historical response-score margins and fit
failures are kept separate and are not fresh final-answer accuracy results.

`development_progress_v4_9.py` reuses the frozen candidate identities, response
parser, K prefixes and selection seal. It computes first/majority/random/oracle
as soon as actual records are available. Missing PRM scores produce separately
reported fallback outcomes, never claimed PRM-guided accuracy. It reports
partial denominators and preserves the conditional-reference exclusion. Imported
observations alone cannot authenticate a hardware run; execution-ledger evidence
is additionally required. Eight synthetic regression tests exercise these cases.

The complete local offline suite passed **960 tests**. CI verifies software
behavior, not Arabic semantic accuracy. Source counts remain 6,000 ArMATH records:
3,533 source-tagged novel candidates and 2,467 translated records, kept separate.

Next: finish the separately versioned verified `.bin`/`.pt` loader and a new,
bounded fit handoff without reopening the old claim; obtain real local fit
evidence and separately scoped controlled-experiment authorization before model
operations. Independent Arabic reviewers can use the existing private panel
while the runtime blocker is resolved. No full-dataset manual-review gate is added.
