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
| Epoch 2 | 0.00000 | 0.01132 | 0.00000 |

Epoch-1 synthetic recapture submetrics: AuDET `0.006408`, APCER@1%BPCER
`0.032`. Epoch-2 submetrics: AuDET `0.004554`, APCER@1%BPCER `0.018`.

Independent FantasyID validation rejected both adapted checkpoints. Four-crop
scores were `0.97334` for the unadapted epoch-12 initialization, `0.97500` for
adaptation epoch 1, and `0.97327` for epoch 2. The apparent synthetic-holdout
gain therefore did not transfer cross-corpus. These checkpoints are excluded
from the private blend.

## 2026-07-11 — independent capture-card evaluation

The public MIT-licensed ETRI_MobilityAI capture card was evaluated on all 1,385
rows of the current FantasyID test manifest (300 bona-fide and 1,085 attacks).
No FantasyID image was used for training or weight updates.

| Model / blend | FREUID | AuDET | APCER@1%BPCER |
| --- | ---: | ---: | ---: |
| DINOv2-B, 896 px | 0.72570 | 0.39035 | 0.82304 |
| DINOv2-B, 1120 px | 1.00000 | 0.30722 | 1.00000 |
| RegNetY-160, 1120 px | 0.31606 | 0.09649 | 0.44977 |
| Equal three-model blend | 0.43509 | 0.15741 | 0.57512 |
| Aggressive fixed blend (0.005, 0, 0.995) | **0.29232** | — | — |
| Conservative fixed blend (0.015, 0, 0.985) | 0.31911 | — | — |

The tiny DINOv2-896 component prevents catastrophic RegNet-only failures on
the scan and Netherlands subgroups. Stratified bootstrap selection favored the
aggressive blend on point score, mean, median, and 75th percentile. The
conservative blend had the best 90th/95th-percentile tail risk. Both blends and
their exact coefficients were frozen before private-test release; the public
leaderboard is used only as a distribution diagnostic.

### Public-distribution diagnostic

Both frozen capture blends were run on all 7,821 available public images. The
two-model pass took 7 minutes 24 seconds on one local RTX 3090. Linear scaling
to 134,997 private images is about 2 hours 8 minutes on the same, slower GPU,
providing margin under the six-hour single-A100 limit.

| Variant | Kaggle id | Public FREUID | Hidden rows |
| --- | ---: | ---: | ---: |
| Aggressive `(0.005, 0, 0.995)` | `54585392` | **0.13701** | 134,997 fixed to 0.5 |
| Conservative `(0.015, 0, 0.985)` | `54585394` | 0.14068 | 134,997 fixed to 0.5 |

The public scores are expected to trail the born-digital MaxViT diagnostic
because these candidates target the organizer-described private acquisition
shift. The aggressive blend improves the upstream capture card's reported
public score of about `0.169` while also winning the independent proxy point
estimate. It remains the default private candidate; the conservative variant
is a pre-frozen tail-risk hedge.

## Rejected shortcuts

- File size/JPEG header features reached random performance when document type
  was held out (AUC `0.48695`), despite type-specific random-split leakage.
- No exact SHA-256 duplicates were found between the 10,017-image train subset
  and the 7,821-image public test.
- Coarse perceptual hashes collide heavily because layouts/templates repeat;
  they are not evidence of sample leakage and are not used for predictions.
- Public hidden-row placeholder tuning is forbidden and technically invalid
  because the organizer confirmed evaluator cross-talk.

## 2026-07-11 — rejected unseen-FDA hedge

The two additional frozen models from the public ETRI_MobilityAI unseen-FDA
card were hash-verified and evaluated on the same untouched FantasyID manifest.
The large FDA ViT and ConvNeXt models each scored `1.00000`; their equal blend
scored `0.99451` (AuDET `0.58767`, APCER@1%BPCER `0.99724`). Adding them equally
to the accepted capture pair degraded the score to `0.96057`. Their signals
also had low or negative rank correlation with the strongest capture model,
but this was harmful rather than complementary at the strict operating point.

This hedge is rejected before private-test release. It is not packaged, not
submitted, and not eligible for post-freeze resurrection based on private-test
inspection.

## 2026-07-12 — rejected public-model and inference-time candidates

All tests below use the untouched 1,385-row FantasyID proxy. They do not use
private images or labels.

- The public Apache-2.0 ARGUS EfficientNet-B4 checkpoint
  (`c5039239872867a2ca18220e5bad790981e5061430f9fb5333a5472b2ccd520f`)
  scored `1.00000`. Every probability blend including it was worse than the
  accepted two-model capture blend, so it is excluded.
- JPEG quality-90 inference gave the RegNet a marginal standalone improvement
  (`0.31525` versus `0.31606`), but its best two-model blend was `0.30398`,
  worse than the accepted aggressive blend (`0.29231`). It is excluded.
- Horizontal-flip inference produced an attractive point score of `0.27570`,
  but its scan subgroup rose from `0.47381` to `0.62486`. A 1,000-resample
  stratified bootstrap gave mean/90th/95th-percentile scores of `0.34265`,
  `0.55112`, and `0.56768`, compared with `0.30154`, `0.37243`, and `0.38591`
  for the accepted aggressive blend. It is excluded.

These candidates are deliberately not submitted, packaged, or eligible for
post-release selection. The frozen aggressive and conservative original-view
blends remain the only final candidates.
