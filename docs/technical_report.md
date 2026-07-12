# FREUID Challenge 2026 Technical Report

Team: curiousiam

Kaggle username: curiousiam

Repository: https://github.com/jigyasu2004/freuid-2026

Frozen commit: supplied in the official Kaggle reproducibility reply

## Abstract

FREUID 2026 asks for a continuous identity-document fraud score under a severe
test shift. The public split contains primarily born-digital examples from seen
document types, while the private split is approximately 95% of evaluation and
emphasizes captured or physical samples plus two unseen document types. We use
a capture-oriented ensemble of public Double-Trace Consistency detectors. A
high-pass trace branch complements RGB features and measures patch-level trace
consistency. Independent selection on the public FantasyID capture corpus
rejected a synthetic-recapture MaxViT adaptation and selected a two-model blend:
DINOv2 ViT-B at 896 pixels with weight 0.005 and RegNetY-160 at 1120 pixels with
weight 0.995. A pre-frozen conservative hedge uses weights 0.015 and 0.985. The
official lower-is-better FREUID score combines AuDET and APCER at 1% BPCER.
The born-digital diagnostic scored 0.00115 on the public leaderboard; selection
instead prioritizes independent capture validation because public performance
is not representative of the private distribution. Source, exact weights,
hashes, and a no-network Docker workflow are public and reproducible.

## 1. Introduction

Identity-document fraud includes localized digital editing, generative
replacement, physical alteration, printing, scanning, and camera recapture.
The acquisition process can overwrite the high-frequency evidence learned from
born-digital data, while unseen layouts make semantic or template memorization
unsafe. FREUID's private design therefore makes this a domain-generalization
problem rather than an ordinary random image-classification split.

For labels y and scores s, AuDET is 1 minus ROC-AUC on linear DET axes. The
second component is the smallest empirical APCER achievable without exceeding
1% BPCER. If a and p are these two errors, the official score is 1 minus the
harmonic mean of (1-a) and (1-p). Lower is better. The strict APCER operating
point motivates attention to worst-domain failures rather than average AUC.

## 2. Method

The final candidate uses two pretrained Double-Trace Consistency (DTC)
classifiers from the public ETRI_MobilityAI FREUID release, pinned at commit
79988e946d51145637dd2600853fb9ee3b538ed5. Each classifier fuses an RGB
backbone with a forensic branch formed from high-pass residuals. The branch
encodes both a global trace feature and spatial patch embeddings; distribution
statistics of patch similarities capture whether acquisition traces remain
internally consistent. A sigmoid converts each logit to a fraud probability.

Model A uses a DINOv2 ViT-B/14 backbone at 896 pixels. Model B uses a
RegNetY-160 backbone at 1120 pixels. The default submission score is
0.005 times Model A plus 0.995 times Model B. The independently frozen
tail-risk variant uses 0.015 and 0.985. There is no score fitting, routing,
test-time augmentation, parameter update, or test-time adaptation.

The upstream checkpoints were trained with the official FREUID training set,
public captured-genuine corpora (MIDV-500, MIDV-2019, MIDV-Holo, MIDV-2020,
and BID), ImageNet/DINOv2 initialization, heavy print-and-capture augmentation,
TraceMix, and Fourier-domain appearance randomization. Full original training
details and code are retained in the pinned submodule. We use the checkpoints
as public pretrained resources and do not claim their original training as our
work.

## 3. Data and validation

The official training archive contains 69,352 images: 40,005 bona-fide and
29,347 fraudulent. It has five document types from Benin, Egypt, Guinea,
Mauritius, and Mozambique. Only 20 training rows are captured; 69,332 are
digital. The available public test contains 7,821 images, whereas the full
submission template has 142,818 IDs. Competition images are used under the
organizer's non-commercial research terms and are never redistributed.

FantasyID v1 (DOI 10.34777/c966-nn94) is used only as an independent validation
corpus, never for training. We evaluate all 1,385 rows in its current test
manifest: 300 bona-fide and 1,085 attacks across different fantasy layouts and
physical acquisition devices. The record lists CC BY 4.0 and CC0 components.

Validation is deliberately cross-corpus. A deterministic synthetic-recapture
holdout made a low-learning-rate MaxViT adaptation look strong, improving from
0.22216 to 0.01132, but FantasyID rejected the change: unadapted, epoch-1, and
epoch-2 scores were 0.97334, 0.97500, and 0.97327. Those checkpoints are not
used. This negative transfer illustrates why same-source augmentation
validation is insufficient.

On FantasyID, Model A scored 0.72570 and Model B scored 0.31606. Model B alone
had catastrophic failures on scan and Netherlands subgroups. A small Model A
weight stabilized these groups. The aggressive blend scored 0.29232 overall
and was best on bootstrap point estimate, mean, median, and 75th percentile.
The conservative blend scored 0.31911 and had the best 90th and 95th percentile
bootstrap tail risk. Both coefficients were chosen before private-test release.

## 4. Inference

The entrypoint indexes every supported image in a flat /data directory, decodes
it as RGB, applies the checkpoint's deterministic evaluation resize and
normalization, performs one forward pass per model, and writes
/submissions/submission.csv with exactly id,label. IDs are filename stems and a
higher label means more confidence in fraud. An unreadable image receives 0.5.

Public inference on a local NVIDIA RTX 3090 processed 7,821 images with the two
models in 7 minutes 24 seconds. Linear scaling to all 134,997 hidden images is
approximately 2 hours 8 minutes on the same GPU, providing margin under the
single-A100 six-hour limit. The output is validated for complete unique IDs,
finite values, range, and template ordering before upload.

## 5. Results

The three-checkpoint four-crop MaxViT public diagnostic scored 0.00115 and was
31st of 252 teams at the scoring snapshot. It is useful evidence for the
born-digital public distribution but is not selected for the captured private
distribution. The equal three-model DTC capture card scored 0.43509 on the
current FantasyID manifest. Removing the failing 1120-pixel DINOv2 member and
reweighting the two remaining public checkpoints improved this to 0.29232.
The aggressive and conservative blends scored 0.13701 and 0.14068 on the public
leaderboard, respectively. Private labels were unavailable and were never used
for model selection.

## 6. Reproducibility

The repository is MIT licensed. The upstream source is an MIT-licensed Git
submodule pinned to an immutable commit. Docker dependencies and the two public
release checkpoints are pinned; SHA-256 verification fails the build if either
weight differs. Build-time network access retrieves the weights, but they are
baked into the image. Inference runs with --network none and pretrained=False.

Reproduction commands are:

- git clone --recurse-submodules https://github.com/jigyasu2004/freuid-2026
- docker build -t freuid-2026:freeze .
- docker run --rm --gpus all --network none -v IMAGES:/data:ro -v OUTPUT:/submissions freuid-2026:freeze

The default variant is aggressive. Add -e FREUID_BLEND=conservative before the
image name for the pre-frozen tail-risk hedge. The Docker image writes only the
required CSV under /submissions. A local one-image GPU smoke test passed. Exact
dependency versions, hashes, external-resource provenance, experiment results,
and official-rule audit are retained in the repository.

## 7. Team and contributions

The Kaggle team and username are curiousiam. Model selection, independent
validation, ensemble design, integrity checks, reproducibility engineering,
and documentation were performed for this entry. The original DTC architecture,
training implementation, and public checkpoints are credited to the
ETRI_MobilityAI authors in the upstream repository and third-party notice.

## References

- FREUID Challenge 2026: https://freuid2026.microblink.com/
- Official FREUID metric: https://www.kaggle.com/code/irelic1/freuid-score
- Pinned DTC source and checkpoints: https://github.com/hoppery/freuid-challenge-2026
- FantasyID v1: https://doi.org/10.34777/c966-nn94
- DINOv2: Oquab et al., Transactions on Machine Learning Research, 2024.
- RegNet: Radosavovic et al., CVPR 2020.
- Fourier Domain Adaptation: Yang and Soatto, CVPR 2020.
