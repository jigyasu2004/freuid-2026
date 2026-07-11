# Experiment log

All timestamps are UTC. Lower FREUID Score is better. Unreleased submission
rows always use the fixed placeholder `0.5`.

## 2026-07-11 — public diagnostic

Public MIT-licensed initialization/diagnostic from
`hungpv297/freuid2026-submission@2927f711`: three neighbouring
`maxvit_base_tf_512` checkpoints, four edge-midpoint crops per checkpoint.

- Kaggle submission id: `54584338`
- Public FREUID: `0.00115`
- Public leaderboard position at scoring time: 31 / 252 teams
- Runtime: about 22 minutes for 7,821 images on local RTX 3090, batch size 4
- Hidden rows: 134,997 values fixed to `0.5`

This reproduces the cited public result exactly. It is a diagnostic hedge, not
the primary private model, because the private set emphasizes captured images
and unseen layouts.

## 2026-07-11 — low-LR synthetic recapture adaptation

Initialization: public MaxViT epoch-12 checkpoint above. Training data: a
deterministic 10,017-image subset balanced across five document types and both
labels, with all 20 real captured rows reserved from adaptation. Training uses
only competition train images; no test images update weights.

| Stage | Clean | Synthetic recapture | 20 real capture rows |
| --- | ---: | ---: | ---: |
| Initialization | 0.00000 | 0.22216 | 0.00000 |
| Epoch 1 | 0.00000 | 0.01937 | 0.00000 |

Epoch-1 synthetic recapture submetrics: AuDET `0.006408`, APCER@1%BPCER
`0.032`. Selection remains provisional until evaluation on the independent
FantasyID captured proxy.

## Rejected shortcuts

- File size/JPEG header features reached random performance when document type
  was held out (AUC `0.48695`), despite type-specific random-split leakage.
- No exact SHA-256 duplicates were found between the 10,017-image train subset
  and the 7,821-image public test.
- Coarse perceptual hashes collide heavily because layouts/templates repeat;
  they are not evidence of sample leakage and are not used for predictions.
- Public hidden-row placeholder tuning is forbidden and technically invalid
  because the organizer confirmed evaluator cross-talk.
