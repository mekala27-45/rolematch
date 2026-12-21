# RoleMatch

[Open the evidence reader](https://mekala27-45.github.io/rolematch/)
to compare three fictional work samples against one machine learning job.
Select Kubernetes, then switch from **Mixed evidence** to **Detailed work**.
The first sample claims expertise. The second cites a migration and recovery
test. The reader shows which line earned credit and why.

RoleMatch is an offline Python tool that matches a resume to a job
description. It shows the strongest source line for each named skill,
flags unsupported claims and identifies gaps.

## Problem and user

Keyword counts tell a candidate almost nothing. A resume can mention a
skill once in a skills list and look identical to a resume that shipped
production work with it. Hiring teams and candidates both need the
middle ground: which requirements have real evidence behind them, which
are thin claims, and which are missing entirely.

rolematch is built for a candidate tailoring a resume to one role, and
for anyone reviewing that tailoring work. It extracts requirements from
the job description, maps each one to the strongest resume line that
supports it, scores coverage with explainable weights, flags unsupported
claims, and suggests rewrites tied to evidence already in the resume.
Suggestions never invent experience. A gap with no evidence gets a plain
statement that there is nothing to rewrite from.

## Quickstart

Requires Python 3.11 or newer. DuckDB backs the local analytics store.

```bash
pip install duckdb
PYTHONPATH=src python -m rolematch demo
PYTHONPATH=src python -m rolematch match --resume examples/resume.txt --job examples/job.txt
PYTHONPATH=src python -m rolematch match --resume examples/resume.txt --job examples/job.txt --json
PYTHONPATH=src python -m rolematch eval
```

Record runs and read history back from the analytics store:

```bash
PYTHONPATH=src python -m rolematch match --resume examples/resume.txt --job examples/job.txt --db runs.duckdb
PYTHONPATH=src python -m rolematch history --db runs.duckdb
```

Run the tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Installing the package also works: `pip install .` provides the
`rolematch` command with the same subcommands.

## Rebuild the evidence reader

The static demo uses the same Python matcher as the CLI. It reads
`examples/job.txt` and three fictional samples in `scripts/build_demo.py`.
The generated `docs/examples.js` includes the public sample lines, citations,
scores, flags, suggestions and scores from three identity swaps. Keep
personal data out of these samples.

From the repository root, run

```bash
PYTHONPATH=src python scripts/build_demo.py
PYTHONPATH=src python -m unittest discover -s tests -v
```

Open `docs/index.html` locally to preview the result. No web server or
JavaScript build step is required. Commit the regenerated examples with
changes to the inputs or scoring logic. The test suite checks that the
generated data is current and that each cited skill occurs in the
corresponding line of the selected sample.

## How scoring works

Requirement extraction scans the job description against a skill
taxonomy with aliases, so Postgres counts as PostgreSQL and k8s counts
as Kubernetes. Weights come from the wording around each skill:

- Required wording or a requirements section: weight 2.0
- Plain mention: weight 1.0
- Preferred wording or a preferred section: weight 0.5
- A stated years floor adds 10 percent per year, capped at five years

Evidence mapping finds the strongest resume line mentioning each skill.
Strength comes from visible signals only: a plain mention scores 0.6,
surrounding work context adds 0.1, an action verb adds 0.1, and a metric
adds 0.2, capped at 1.0. A skill that appears only inside a long comma
separated skills list is capped at 0.5, because a list entry is a claim,
not evidence of work. Strength at or above 0.8 is strong, at or above
0.5 is partial, below that is weak, and no mention is missing.

Coverage equals the sum of each weight times its strength, divided by
the total weight. The CLI demo and **Mixed evidence** example both match
9 of 11 extracted skills for 90.8% weighted coverage. They lack Tableau
and Terraform and flag a Kubernetes claim without supporting work detail.
The **Skills list** example scores 38.3% and **Detailed work** scores 100%.
The matcher counts both Spark and Databricks when the posting says
“Spark or Databricks”. These scores describe textual coverage only.

Unsupported claim flags cover two shapes: expertise language for a
skill with no supporting detail anywhere else in the resume, and vague
impact language with no metric attached.

Rewrite suggestions stay tied to evidence. They cover mirroring the job
term when the resume uses an alias, moving a skills list entry into an
experience bullet, adding a metric to a line that lacks one, and naming
adjacent evidence for a gap without claiming the missing skill.

## Fairness design

Identity stripping runs before any scoring. Name lines, email, phone,
profile links, and location lines are removed from the evidence pool.
School names are removed from kept lines while degree words stay, since
a degree can be a real requirement and an institution name cannot.
City and state pairs are removed from kept lines as well.

The evaluation suite swaps three fictional identity variants into
each labeled case and checks for identical coverage. The reader lets
you compare the same check for each public sample. Unusual header
formats may still leave identity text in the evidence pool.

## Architecture

```text
job text ----> requirements ----+
                                |
                                v
resume text -> text (identity   evidence ----> scoring ----> MatchResult
               stripping) ----> mapping        |               |
                                               v               v
                                          fairness        analytics
                                          checks          (DuckDB)
```

- `taxonomy.py` holds canonical skills, categories, and aliases with
  word bounded matching, so short names do not fire inside longer words.
- `text.py` splits lines and strips identity fields.
- `requirements.py` extracts weighted requirements with source lines.
- `evidence.py` maps requirements to resume lines and flags unsupported
  claims.
- `scoring.py` computes coverage, gaps, and rewrite suggestions.
- `fairness.py` swaps identity variants and checks score invariance.
- `analytics.py` records runs in DuckDB and answers history and skill
  aggregate queries.
- `evaluation.py` holds the labeled set, metrics, and quality gates.
- `adapter.py` defines the model adapter interface. The shipped adapter
  is deterministic and offline. A hosted model adapter would have to
  return the same shapes and pass the same gates, including identity
  invariance, before its scores could sit next to the deterministic
  ones.
- `cli.py` provides the demo, match, eval, and history subcommands.

The matching core has no DuckDB dependency, so scoring stays fast and
testable on a bare interpreter. DuckDB is the analytics layer: match
runs, requirement coverage aggregates, and history queries. When DuckDB
is not installed, the store falls back to the standard library sqlite3
module with the same schema, and reports which backend is in use.

See `docs/architecture.md` for module detail and
`docs/evaluation.md` for the labeled set design.

## Evaluation results

The labeled set has 48 resume and job description cases: 12 hand
written cases across machine learning, backend, frontend, data,
platform, analytics, mobile, and cloud roles, plus 36 constructed cases
whose ground truth is exact by construction. Measured with
`python -m rolematch eval`:

```text
Labeled cases: 48
Requirement extraction precision: 1.000
Requirement extraction recall: 1.000
Evidence mapping accuracy: 1.000 over 201 requirement instances
Fairness invariance: 1.000 (48 of 48 cases identical under identity swaps)
```

Gates sit below the measured numbers as a regression floor: precision,
recall, and evidence accuracy at 0.95, fairness invariance at 1.0. The
eval subcommand exits nonzero when any gate fails. The taxonomy is
finite, so perfect extraction on this set means the set stays inside
known skills. It is a regression guard, not a claim about arbitrary job
postings. Known limits below say more.

## Security and privacy

Resumes are sensitive, so the design keeps everything local:

- No network calls anywhere in the package.
- No keys, tokens, or accounts.
- The analytics store records hashes of the resume and job text, never
  the text itself, plus skill level results.
- Input files are read from paths the user passes on the command line.
  Nothing is uploaded, shared, or written anywhere else.

## Observability

Each recorded run stores a run id, timestamp, coverage, matched and gap
counts, input hashes, and one row per requirement with skill, category,
weight, strength, and status. The history subcommand reads recent runs
and aggregates coverage by skill across runs, which makes it easy to
see whether tailoring work is actually closing gaps over time.

## Known limits

- The skill taxonomy is a fixed list. Skills outside it are invisible to
  extraction until they are added to `taxonomy.py`.
- Matching is lexical. Synonyms outside the alias list do not match, and
  a skill implied by work description without being named is missed.
- Evidence strength rewards visible signals such as metrics and action
  verbs. Strong work described plainly can score below weaker work
  described with numbers.
- Identity stripping covers common header shapes, school names, and
  city and state pairs. Unusual layouts can leave identity text in the
  evidence pool, though it only matters if that text names a skill.
- Plain text input only. PDF and document parsing belong in a separate
  ingestion step.
- Scores compare one resume against one job description. They are not a
  ranking across candidates and should not be used as one.

## Roadmap

- Grow the taxonomy from real postings, with alias review per addition.
- Add document ingestion for PDF resumes while keeping line mapping.
- Track requirement weight drift across postings for one role family.
- Add a hosted model adapter behind the existing interface, gated by
  the same evaluation suite.
- Export a shareable match report with evidence lines and gaps.

## License

MIT. See `LICENSE`.
