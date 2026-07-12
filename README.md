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

Clone submodules, build the frozen image, and run it without network access:

```bash
git clone --recurse-submodules https://github.com/jigyasu2004/freuid-2026
cd freuid-2026
docker build -t freuid-2026:freeze .
mkdir -p output
docker run --rm --gpus all --network none \
  -v /absolute/path/to/flat-images:/data:ro \
  -v "$PWD/output":/submissions \
  freuid-2026:freeze
```

The default `aggressive` blend is `(0.005, 0.995)` over the pinned DINOv2-896
and RegNetY-160 checkpoints. The independently frozen tail-risk hedge is
selected with `-e FREUID_BLEND=conservative` and uses `(0.015, 0.985)`. Both
variants were selected before private-test release; neither performs training,
test-time adaptation, or network access.

The required technical report is available as
[`docs/technical_report.pdf`](docs/technical_report.pdf). Rebuild it from the
tracked Markdown source with:

```bash
uv run --with 'reportlab>=4,<5' python scripts/build_report.py
```

Operational freeze and finalization gates are tracked in
[`docs/freeze_checklist.md`](docs/freeze_checklist.md).

## Status

Authenticated data audit and baseline benchmarking are complete; frozen
private-track candidates are undergoing public-distribution diagnostics.

- Train: 69,352 images; 40,005 bona-fide and 29,347 fraudulent.
- Training domains: five document types; 69,332 digital and only 20 captured.
- Available public test: 7,821 images.
- Full submission template: 142,818 ids, implying 134,997 private images are
  released near the freeze.
- Private evaluation: stronger captured/physical emphasis and two document
  types absent from both train and public test.

The archive is 17.51 GB compressed and does not fit the remaining local disk.
Data is streamed selectively: the full public test plus a deterministic,
balanced 10,017-image training subset. Final inference is designed to stream
the later private archive without retaining all images locally.

The first public diagnostic (three MaxViT checkpoints, four crops) scored
`0.00115`. It is retained as a born-digital public hedge, not selected as the
private model. Cross-corpus FantasyID validation instead selected two fixed
capture-oriented blends before the code freeze; see `docs/experiments.md`.

The frozen aggressive and conservative capture blends score `0.13701` and
`0.14068` on the born-digital public leaderboard. Their shared two-model pass
took 7 minutes 24 seconds for 7,821 images on an RTX 3090, extrapolating to
about 2 hours 8 minutes for the hidden image count on the same GPU.
