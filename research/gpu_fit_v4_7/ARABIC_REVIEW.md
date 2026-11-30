# Practical Arabic mathematics review: existing twelve development problems

This is review preparation, not a completed benchmark. The published ArMATH
wording and original equations remain unchanged. `novel` is a source-declared
origin tag, not proof of independent Arabic authorship. These cases were selected
for development and already exposed to technical review: do not call them held-out.

1. The student coordinator assigns two actual Arabic-speaking mathematics
   assessors who did not author the traces and can work independently. Record
   real qualifications and any prior exposure privately in the existing
   `reviewers.csv`. Keep the identity crosswalk private. A different qualified
   person adjudicates disagreements; until assigned, adjudication is pending.
2. Give each assessor `questions_first_pass.html` and only their own
   `reviewer_a_reference_review.csv` or `reviewer_b_reference_review.csv`.
   Independently solve each question, preserving original wording and units.
   Record missing assumptions, linguistic ambiguity, mathematical validity,
   answer and actual date. Developer self-review goes in the separate developer
   worksheet. Leave unavailable decisions empty; never substitute AI judgments.
3. Seal/save each original first-pass worksheet with a SHA256 before exchanging
   answers or opening `technical_keys_NOT_HUMAN.json`. That file contains eleven
   existing technical keys and one conditional boat-cost exclusion. It contains
   AI/automatic reasoning, not human ground truth. Discuss discrepancies only
   after both independent submissions; retain both original files and all dissent.
4. For original Arabic reasoning, the actual author writes their own solution in
   Arabic, states developer/student authorship and any answer/AI exposure, and
   preserves a versioned text file. Do not translate English reasoning, copy a
   source solution or submit AI text as personal work. Record the trace and
   per-step hashes in the existing `traces.csv`. No trace is supplied by this kit.
5. Each assessor independently labels each real step using the existing
   `assessor_a.csv`/`assessor_b.csv` and `HUMAN_ANNOTATION.md`: `correct`,
   `incorrect`, `neutral` or `uncertain`; first error; local validity; dependence on earlier errors;
   and final-answer correctness. Labels come from the Arabic trace itself,
   never inherited English PRM800K labels. Neutral steps remain masked and
   uncertainty is never converted to a positive label. Record actual active time in
   `timing.csv`; do not infer hours from an empty worksheet.
6. Adjudicate differences using the existing `adjudication.csv`, binding both
   original assessment-row hashes. An unresolved dispute stays unresolved. A
   developer or AI cannot turn disagreement into independent human acceptance.

The copied v3.2 instructions describe a twenty-slot collection pilot. Here their
rubric and CSV headers are reused for the frozen twelve-problem development
cohort; the twenty-slot validator is not an eligibility validator for this packet.
Reference-review CSVs are twelve-item data-entry aids, not signed human evidence.
CSV cells should be imported as UTF-8 text; do not execute source text as formulas.

**Immediate endpoint decisions:** keep the boat equal-sharing case excluded unless
the ambiguity is genuinely resolved and documented in a separate versioned
decision. Eleven technical keys permit only provisional development analysis;
human mathematical checks remain needed. No new native-benchmark eligibility is
created. Recheck structure/family leakage before selecting any final held-out set.

**After a separately approved model experiment:** freeze one shared Arabic
candidate pool, retain failed/missing candidates, and use it unchanged for the
first-candidate, seeded-random, majority, base-NF4, adapter-NF4 and oracle analyses.
Compare paired final-answer accuracy on the same endpoint-eligible problems;
report coverage and problem-level uncertainty. Do not use step-score margins as
proof of solving gains. Missing outputs and scoring failures remain visible.
The twelve cases cannot support general Arabic-native benchmark claims.

Keep populated worksheets, reviewer identities, private receipts and logs local.
Share a sanitized summary of counts and unresolved issues. No generation/scoring
allowance, training export, original Arabic trace or human label is created by
preparing or opening this packet.
