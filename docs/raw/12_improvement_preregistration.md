# Improvement track pre-registration (written before any improvement run)

Date: 19 December 2026. Status: registered before notebook 07 is executed.
Nothing in this document changes the submitted lab results or the locked
field scores.

## Lockbox rules (apply to every candidate below)

1. The 71-photo PlantDoc field test was scored once and is locked
   (`09_field_test_predictions.csv`, `models/field_score_lock.json`).
   It is never rescored, and no candidate, weight, threshold, or pipeline
   choice is made by looking at its results.
2. Selection uses only: lab validation (3,332 photos), stress-validation
   sets derived from lab validation (section 2), and the PlantDoc-train
   holdout (section 3). The holdout is selection-only forever: no
   candidate is ever trained on it.
3. Track B training (later notebook) uses only
   `12_plantdoc_train_pool.csv` photos. Holdout photos are excluded by
   manifest, not by trust.
4. New checkpoints get new names. `resnet18_colour_best.pth` and
   `resnet18_segmented_best.pth` are never overwritten. The operator
   re-verifies their hashes against `field_score_lock.json` after every
   run (notebook 07 itself does not read the lock file).
5. Every run, pass or fail, is reported in the final table. Retrain
   winners need a seed-43 confirmation run before shipping to the
   prototype. Ship freeze: 29 December 2026.
6. Frozen abstention thresholds stay frozen (colour 0.999750,
   segmented 0.998127). No recalibration on field-domain photos.

## 1. Why selection needs new sets

Lab validation is saturated (colour 0.9884, 30 errors of 3,332) and does
not rank field transfer. The owner decision (19 Dec 2026) is a two-metric
gate: a small lab drop (at most 0.01) is acceptable only with clear gains
on stress-validation and the PlantDoc-train holdout.

## 2. Stress-validation sets (from lab validation only)

Deterministic transforms of the 3,332 colour validation photos. Design
researched 19 Dec 2026, magnitudes anchored to Xiang et al. 2026
(Frontiers in Plant Science) lab-to-field shift measurements (saturation
shift +0.159 was the largest): S1 gray background composite with the
provided mask feathered, S2 blurred donor-background swap (seed-0
permutation, donor blurred radius 6), S3 saturation +41/255 with hue
untouched, S4 Gaussian blur (kernel 9, sigma 2.0) plus diagonal shadow
ramp to 0.70. Full parameters live in notebook 07 section 3. Stress
scores rank candidates; they are never reported as predicted field
scores. The segmented model is not stress-evaluated (its native input
already has a uniform black background).

## 3. PlantDoc-train holdout manifest and audit

Built by `src/13_build_plantdoc_manifests.py` from the cleaned manifest
(797 train photos), researched method: sha256 exact check, then pHash
and dHash at one shared best alignment over identity/mirror/rotation
variants. Hard exclude: pHash at most 8, or (dHash at most 8 and pHash at
most 14). Review exclude, same class only: pHash at most 16 and dHash at
most 14 and colour-histogram L1/2 at most 0.40 at best alignment. Whole
near-duplicate clusters are assigned to one side only.

Measured audit outcome (19 Dec 2026, `12_plantdoc_audit_summary.json`):

- Exact sha256 overlap with locked 71: 0 photos.
- Excluded hard: 2 photos. Both are mirrored copies of locked photos,
  visually confirmed on contact sheets (pHash 0 and 2, potato early
  blight). Cross-class hard flags: 0.
- Excluded review (same class): 0 photos. Colour-histogram negative
  calibration (200 random same-class different-photo pairs): median
  distance 0.593, only 12.5% at or below 0.40, so the review tier is
  discriminative on this collection.
- Self-calibration: transformed copies of all 71 locked photos
  (resize 50%, flip, 5% crop, JPEG quality 60) are caught 71/71, all in
  the hard tier, under the final rule.
- Remaining: 795 photos in 783 clusters (largest cluster 2 photos).
- Holdout achieved: 128 photos (target 15% per class of remaining,
  whole-cluster assignment with +1 per-class slack, hence 128 rather
  than 119, seed 42). Per class: potato early blight
  15, potato late blight 14, tomato Septoria leaf spot 19, tomato
  bacterial spot 15, tomato early blight 11, tomato healthy 9, tomato
  late blight 15, tomato leaf mold 13, tomato mosaic virus 7, tomato
  yellow leaf curl virus 10. Pool: 667 photos.
- Verification inside the generator: hard edges across pool/holdout 0,
  locked sha256 in outputs 0.

An earlier loose rule (independent minima per hash, review band for any
class) excluded 416 of 797 photos, mostly false hits on similar
stock-style leaf photos (dHash collisions). It was discarded after
visual audit and replaced by the rule above. Residual risk, stated
honestly: heavier crops (10%+) and arbitrary-angle rotations can evade
hash tiers per published measurements, and same-leaf different-photo
pairs are not caught by hashes at all. The holdout is small (mosaic
virus n=7), so per-class holdout numbers are noisy; macro-F1 is the
selection metric, not single classes.

## 4. Candidates and ship gates

Inference-only candidates (notebook 07, frozen checkpoints):

- **Colour TTA-4** (average of original, hflip, vflip, both flips).
  Ship if holdout macro-F1 improves at least +0.02 over single-pass
  colour on the same holdout, lab drop is at most 0.01, and the
  colleague confirms 4x CPU latency is acceptable on the Space.
- **Colour WiSE-50** (backbone interpolated 50/50 with ImageNet
  weights, alpha fixed a priori, head unchanged). Same numeric gates as
  TTA, no latency gate (zero extra cost).

Retrain candidates (later notebooks, gates fixed here):

- **Strong-augmentation colour** (field-simulating photometric and
  crop changes, hue capped). Ship if lab drop at most 0.01 vs 0.9884,
  mean stress S1-S4 macro-F1 improves at least +0.02 over frozen colour
  stress mean, holdout not worse than -0.01 vs frozen colour, and
  seed-43 confirmation stays within tolerance.
- **GrabCut-matched segmented** (trained on GrabCut outputs of train
  colour photos instead of provided masks). Ship if it beats frozen
  segmented on GrabCut-fed lab validation inputs by at least +0.005
  (comparator defined in its own notebook, not the provided-mask
  0.9706%).
- **Track B PlantDoc mix** (fine-tune from frozen colour on pool photos
  plus replay, disclosed as a separate field-trained track). Ship to
  prototype only if holdout gain is at least +0.05 over frozen colour
  and lab drop is at most 0.005. A batch-norm recalibration variant on
  pool photos may be measured on the same holdout.
- **EMA weights / label smoothing** are optional add-ons inside retrain
  candidates, judged by the host candidate gates, never standalone.

Explicitly out of scope for this cycle: bigger backbone swaps (cited
studies found field transfer indistinguishable across architectures),
arithmetic probability ensembling (lab result 0.9862, below colour
alone 0.9884, measured 19 Dec), pseudo-labeling (weak evidence, bias
risk at low base accuracy), learned segmenters in the prototype
(GrabCut stays; rembg U2Net may be A/B-tested later against lab IoU
and the holdout, never against the locked 71), test-time adaptation on
any selection photo, and the frozen DINOv2 probe (separate notebook
and separate pre-registration amendment if pursued).

## 5. Prototype display decision (for the colleague amendment)

Show "Closest match among the 10 lab classes" wording, the raw
confidence as a number, top alternatives, and the frozen-threshold
uncertain banner. Persistent footer states that lab validation was
near-perfect and field performance was much lower, with every result
unverified. No treatment advice. Thresholds displayed are the frozen
0.999750 / 0.998127 values.

## 6. What notebook 07 must reproduce

Sanity anchors before any candidate number is trusted: colour lab
0.9884 and segmented lab 0.9706 within 0.002 (device numeric noise).
If either anchor fails, stop and fix preprocessing or checkpoint
selection; do not interpret downstream rows.
