# Evaluation

The evaluation suite guards four properties: requirement extraction
finds the right skills, evidence mapping matches ground truth, and
identity fields never move the score. Run it with:

```bash
PYTHONPATH=src python -m rolematch eval
```

It prints each metric, checks the gates, and exits nonzero on failure.

## Labeled set

48 cases total.

Hand written cases: 12 resume and job description pairs covering
machine learning, backend, frontend, data engineering, platform,
analytics, mobile, cloud, and natural language processing roles. Each
case lists the expected requirement set and the expected matched set.
Alias handling shows up here, for example Postgres in a resume against
PostgreSQL in a job description.

Constructed cases: 36 cases built from a fixed skill pool. The job text
lists a known requirement set under a requirements header. The resume
carries a metric backed evidence line for a known subset and nothing
for the rest. Ground truth is exact by construction, which makes these
cases a strict regression check on extraction and mapping rather than a
sample of real postings.

Every resume in the set carries a name, contact line, location, and
school line, so the fairness check has identity material to swap.

## Metrics

- Extraction precision: share of extracted skills that are in the
  expected set, pooled across cases.
- Extraction recall: share of expected skills that extraction found,
  pooled across cases.
- Evidence mapping accuracy: for each expected requirement, whether the
  matched verdict equals ground truth, with a real evidence line present
  for matched verdicts. 201 requirement instances in the current set.
- Fairness invariance: share of cases where coverage is identical across
  the original resume and three identity variants with swapped name,
  email, phone, location, and school.

## Gates and measured results

Measured on the current set:

```text
Requirement extraction precision: 1.000
Requirement extraction recall: 1.000
Evidence mapping accuracy: 1.000
Fairness invariance: 1.000
```

Gates are set below the measured numbers as a regression floor:
0.95 for precision, recall, and evidence accuracy, and 1.0 for fairness
invariance. Fairness gets no slack because it holds by construction;
any drop means identity text reached the matcher.

Perfect extraction scores reflect a finite taxonomy and a labeled set
that stays inside it. The suite is a regression guard for changes to
the taxonomy, weights, and evidence rules. It does not estimate
accuracy on arbitrary postings with skills outside the taxonomy, and
the README known limits section says so plainly.

## Extending the set

Add hand written cases in `evaluation._hand_cases` with expected
requirement and matched sets. Keep job text free of taxonomy skills
that are not part of the expected set, including soft skill words such
as communication and leadership, which count as requirements when they
appear. When a new skill joins the taxonomy, add at least one case that
exercises it and one near miss case that should not extract it.
