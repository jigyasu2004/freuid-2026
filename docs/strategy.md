# Modeling and validation strategy

## Governing risk

This is an open-set/domain-generalization problem. A random image split can
leak document templates, capture sessions, identities, manipulation pipelines,
or near-duplicate originals and forgeries across folds. Such a split can look
excellent locally while failing on the private leaderboard.

## Data audit gates

Before training, establish:

1. Exact file/schema/split inventory and label semantics.
2. Class, document-type, country/script, capture, and attack distributions.
3. Exact and perceptual duplicate clusters across all splits.
4. Parent/original/forgery relations and capture-session grouping.
5. Resolution, codec, EXIF, border, scan/camera, and file-size shortcuts.
6. Whether metadata is available at final inference; unavailable metadata must
   not become a required model input.

## Validation hierarchy

Use several views, not one average score:

- Grouped folds that keep identities, templates, source images, and capture
  sessions together.
- Leave-one-document-type/domain-out validation.
- Leave-one-attack-family/tool-out validation when metadata permits.
- A hard holdout that removes the strongest acquisition/codec shortcuts.
- Per-domain AuDET and APCER@1% BPCER, plus worst-domain and bootstrap
  confidence intervals.

Select models on robust rank across these views. Public leaderboard feedback is
a weak additional signal, not the primary optimizer.

## Candidate model families

- Global RGB classifiers: ConvNeXt, EfficientNet, and modern ViT/Swin/DINOv2
  encoders at multiple resolutions.
- Patch/multi-crop streams for localized tampering and print/recapture traces.
- Frequency/residual streams (high-pass, SRM-like, JPEG/DCT cues) with strong
  nuisance augmentation so they cannot dominate via codec shortcuts.
- Semantic/layout consistency: OCR/layout embeddings or vision-language
  features, only if licensing and offline packaging are compatible.
- One-class/anomaly heads trained around bona-fide structure as an ensemble
  diversity source.

## Robustness controls

Augment across JPEG/WebP quality, resize kernels, blur/sharpen, color/gamma,
noise, moire/halftone, perspective, glare, shadows, sensor noise, borders, and
re-encoding. Apply transformations symmetrically across labels and audit each
one for unrealistic artifacts.

## Ensembling

Generate out-of-fold scores for every candidate. Optimize a small non-negative
blend against grouped/domain-shift folds and stress tests. Prefer rank/quantile
blending when score calibration varies across architectures. Keep at least one
semantically distinct and one artifact-sensitive model if both improve the
worst-domain result.

## Freeze discipline

By July 13, the public repository must contain the architecture, training code,
configuration, citations, and frozen weights or deterministic retrieval/build
instructions allowed by the rules. Record hashes for every weight and final
artifact. After freeze, make no modeling or training changes.

