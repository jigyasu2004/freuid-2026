# Competition audit

Last updated: 2026-07-11 UTC.

## Task

Assign each identity-document image a continuous fraud score. A higher score
means more confidence that the image is fraudulent. The threat surface includes
physical manipulation, digital/GenAI editing, and print-and-capture attacks.
FREUID emphasizes under-represented Asian and African document types and
cross-document, cross-attack generalization.

## Evaluation

The official evaluator combines two error measures:

- AuDET: area under the Detection Error Trade-off curve.
- APCER at 1% BPCER: missed-attack rate at a production-relevant false-reject
  budget for bona-fide documents.

Both components are lower-is-better in `[0, 1]`. Let
`g_audet = 1 - AuDET` and `g_apcer = 1 - APCER@1%BPCER`. The minimized
leaderboard score is:

```text
FREUID = 1 - 2 * g_audet * g_apcer / (g_audet + g_apcer)
```

The DET curve uses linear `[0,1] x [0,1]` axes, so AuDET equals
`1 - ROC-AUC`. Tied predictions cross the threshold together. APCER at 1%
BPCER is the lowest attainable APCER without exceeding the empirical 1% BPCER
budget (there is no interpolation between confusion counts).

Official implementation: https://www.kaggle.com/code/irelic1/freuid-score

## Confirmed submission contract

- CSV columns are exactly `id,label`.
- `id` is the image filename without its extension.
- `label` must be a finite float; higher means more likely fraudulent.
- Final Docker input is a flat `/data` image directory.
- Final Docker output is `/submissions/submission.csv`.
- Docker inference runs with `--network none`.

## Confirmed eligibility and data rules

- Team size is at most five; one person may belong to only one team.
- Public pretrained models and public external datasets are allowed when their
  licenses are compatible and all resources are cited.
- Proprietary/non-public external data is not allowed.
- FREUID data is restricted to non-commercial research.
- Prize eligibility requires code under an OSI-approved license, a report, a
  no-network Docker artifact, and exactly one structured reply on the pinned
  Kaggle thread.

## Critical timeline

The organizer's reproducibility page is treated as authoritative and safer
than later dates currently shown on the IJCAI listing:

- 2026-07-13: registration closes; private images are released; public repo and
  code/weights freeze begins.
- 2026-07-15 23:59 AoE: final submission and reproducibility reply due.
- 2026-07-15 through 2026-07-24: organizer verification.
- 2026-07-24: final winner announcement.

After private test release, only inference on private images and updates to
private prediction rows are allowed. Model weights, architecture, and training
code may not change. Documentation and Docker packaging may be updated if
weights stay unchanged. Organizers inspect Git history.

## Sources

- https://www.kaggle.com/competitions/the-freuid-challenge-2026-ijcai-ecai
- https://freuid2026.microblink.com/
- https://freuid2026.microblink.com/reproducibility.html
- https://2026.ijcai.org/competitions/
