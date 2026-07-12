# Freeze and final-submission checklist

Last updated: 2026-07-11 UTC.

## Complete before the July 13 freeze

- [x] Audit official rules, metric, data schema, and evaluator warning.
- [x] Keep unavailable submission rows fixed at `0.5` for honest diagnostics.
- [x] Select the final model family on an independent captured proxy.
- [x] Freeze aggressive and conservative blend coefficients.
- [x] Pin upstream source commit, licenses, checkpoint URLs, and SHA-256 values.
- [x] Package flat-directory inference with no training or test-time adaptation.
- [x] Add OSI-approved MIT license and third-party notice.
- [x] Add Docker build/run documentation and technical report PDF.
- [x] Record negative results and remove rejected models from the final package.
- [x] Run unit tests, lint, CSV integrity checks, and a local GPU inference smoke test.
- [x] Create and push the public GitHub repository at
  `https://github.com/jigyasu2004/freuid-2026`.
- [x] Build and execute the Docker image with `--network none`. GitHub Actions
  run `29176985014` completed both the clean Docker contract and quality jobs;
  the Python entrypoint also passed local GPU smoke tests for both variants.

## July 13 private release — inference only

- [ ] Record the last pre-release public commit SHA before inspecting images.
- [ ] Download or attach the private images without modifying model code,
  weights, architecture, preprocessing, coefficients, or checkpoint choice.
- [ ] Run both pre-frozen variants on all private images on a single GPU.
- [ ] Verify row count, exact ID set, uniqueness, finite values, `[0,1]` range,
  and that public predictions match the corresponding frozen diagnostic.
- [ ] Upload both full submissions; do not tune from private leaderboard output.

## July 15 finalization

- [ ] Select final submissions on the predeclared policy and organizer rules.
- [ ] Fill the submission label/date and 40-character SHA in
  `docs/kaggle_reply.txt`.
- [ ] Confirm the repository and report URLs are public and cloneable with
  `--recurse-submodules`.
- [ ] Post exactly one reply to the pinned Kaggle reproducibility thread before
  23:59 AoE. Do not post a draft or a second reply.
