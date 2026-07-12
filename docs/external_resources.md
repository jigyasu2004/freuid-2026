# External resources and provenance

All external resources must be public before use, license-compatible, cited in
the final report, and available to every participant. Competition images are
never redistributed.

## Official metric

- `irelic1/freuid-score`, Kaggle notebook, organizer-published metric
  implementation.

## Public initialization checkpoint under evaluation

- Repository: https://github.com/hungpv297/freuid2026-submission
- Commit inspected: `2927f711751ba304b3181078fe079d62dabda4d6`
- License: MIT
- Architecture: `maxvit_base_tf_512.in21k_ft_in1k`
- Weight SHA-256 values:
  - epoch 10: `5be208f06494adae71046295ccf27190aff41837f2d5f0a6f5ae4c66c3041d16`
  - epoch 11: `bf3c9678b06f1ad6741f1d2443cb4d5c734576e0a166c1f37ffc405622b89583`
  - epoch 12: `f078019a78660d40c7ad99d74630e9e1696e92437e92d8e86947739914a04e32`

Use is limited to an explicitly cited diagnostic and initialization source.
Any derived checkpoint is trained before the July 13 freeze using the
competition training set only; test images are not used for weight updates.

## Public capture-oriented reference under evaluation

- Repository: https://github.com/hoppery/freuid-challenge-2026
- Commit inspected: `30cec9f71791f43ba187d551479ccb4adfe612cc`
- License: MIT
- The released capture card combines DINOv2/RegNet RGB features with a
  high-pass trace-consistency branch. Its report uses public external captured
  identity-document datasets. The private-track candidate uses only models 0
  and 2 with fixed weights selected on FantasyID before private-test release.
- Weight SHA-256 values:
  - DINOv2-B 896: `990703a5bee241747b527fb4b3aa202f94e5871c100ca6cd1d2cd51308580e48`
  - DINOv2-B 1120 (evaluated, excluded): `c61d1bd76080e4946b187b4330339062ad9107fb8847f73864412d497982714f`
  - RegNetY-160 1120: `e30b6bcfa7636cefa7ae633884ceed290cbee11bcedbff57a77413ffc35699d0`
- Public weight release: `weights-v1` in the repository's GitHub Releases.

The exact upstream commit, architecture, release assets, and hashes are pinned
so the final no-network image can be reproduced without relying on mutable
third-party state.

The same release's two-model unseen-FDA card was also hash-verified and tested
as a possible hedge, then rejected because it scored `0.99451` on the current
FantasyID proxy. Those weights are not part of the final solution.

## Evaluated and excluded public checkpoint

- Repository: https://github.com/mittalpk/ARGUS
- License: Apache-2.0
- Checkpoint evaluated: `champion_efficientnet_b4.pth`, SHA-256
  `c5039239872867a2ca18220e5bad790981e5061430f9fb5333a5472b2ccd520f`
- Result: rejected on the independent captured proxy (FREUID `1.00000`), so
  it is not included in inference, Docker, or a final submission.

No third-party weights, repositories, or datasets are committed here.

## Independent captured proxy

- FantasyID v1: https://doi.org/10.34777/c966-nn94
- Authors: Pavel Korshunov, Amir Mohammadi, Vidit Vidit, Christophe Ecabert,
  and Sébastien Marcel.
- Public release: Zenodo record 17063366, published 2025-09-05.
- Rights shown by Zenodo: CC BY 4.0 and CC0 components.
- Intended use here: validation/model selection only; it is never mixed into
  training. Its 13 fantasy document templates and physical print/capture
  examples provide a legal, cross-corpus proxy for the private acquisition and
  unseen-layout shift. Proxy performance is not assumed to equal private-test
  performance.
