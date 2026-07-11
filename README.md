# FREUID Challenge 2026

Reproducible competition workspace for identity-document fraud detection in
the FREUID Challenge 2026 at IJCAI-ECAI.

The immediate objective is robust out-of-domain detection, not public
leaderboard overfitting. Every experiment must be reproducible and eligible
under the competition's code-freeze and no-network Docker rules.

## Urgent dates

- July 13, 2026, 23:59 AoE: registration closes and private test is released;
  model/training code and weights must already be frozen in a public repository.
- July 15, 2026, 23:59 AoE: final Kaggle submission and complete
  reproducibility reply are due.

The organizer and IJCAI pages have shown inconsistent dates. We use the
earliest date stated by the organizer's reproducibility contract.

## Repository layout

```text
configs/             experiment configuration
docs/                rules, research, and decision log
scripts/             CLI entry points for audits and validation
src/freuid/          reusable metrics and modeling code
tests/               fast correctness tests
data/                local competition data (gitignored)
artifacts/           EDA/model artifacts (gitignored)
submissions/         submission outputs (CSV files gitignored)
```

## Bootstrap

```bash
uv venv --python python3
uv pip install -e '.[dev,vision]'
uv run pytest
```

After authenticating the Kaggle CLI and accepting the competition rules:

```bash
mkdir -p data/raw
uvx --from kaggle kaggle competitions download \
  -c the-freuid-challenge-2026-ijcai-ecai \
  -p data/raw
uv run python scripts/audit_data.py data/raw --output artifacts/data_audit.json
```

Do not copy, publish, or commit competition images. The dataset is restricted
to non-commercial research use.

## Reproducibility contract

Final inference must run without network access, read a flat image directory
mounted at `/data`, and write `/submissions/submission.csv` with columns
`id,label`. `id` is the filename stem; `label` is a finite fraud score, with a
higher value meaning more confidence that the document is fraudulent.

## Status

Project scaffolding and rule audit are in progress. Exact metric behavior,
data schema, split statistics, and model selection will be updated after the
authenticated Kaggle download is available.

