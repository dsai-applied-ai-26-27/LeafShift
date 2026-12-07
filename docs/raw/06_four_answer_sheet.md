# Four-answer sheet - LeafShift (Week 7 plan, Week 9 update)

| Field | Value |
|---|---|
| Project | LeafShift: lab-to-field gap in tomato and potato leaf disease recognition |
| Team | Muhammed Pasic, Emin Hadziabdic, Armin Memisevic |
| Main submission | `docs/Week_06_Handout_LeafShift.docx` |

## 1. Baseline

- **B0, majority class.** Always predicts the most frequent training class (tomato yellow leaf curl virus). It is the floor every model must beat.
- **B1, classical computer vision.** HOG features plus an HSV colour histogram and a linear SVM, trained on the same PlantVillage training split as the CNN and tested on the same PlantDoc images.

**Why beating B1 is meaningful.** Beating B0 only shows that a model learned something. B1 is the cheap alternative to a CNN. It uses only colour and edge statistics of the whole image, so it can exploit class-linked capture cues in PlantVillage too. Noyan (2022) showed such cues for a random forest on 8 background pixels (49.0% accuracy over 38 classes, against 2.6% for random guessing), not for B1. If the fine-tuned CNN does not beat B1 on PlantDoc, its extra complexity has bought no robustness in the field. A win counts only when the macro-F1 difference on the same PlantDoc images is larger than its bootstrap uncertainty: the 95% interval of the difference excludes 0.

## 2. Split

- **PlantVillage: split by group, not by image.** Every retained image has a `split_group_id` in `data/processed/03_plantvillage_leaf_groups.csv`. All images with the same ID go to the same side, training or validation. A random split would leak: in the published leaf maps almost every leaf appears in 4 images. The manifest has 3,362 unique split IDs covering 17,080 images.
- **Frozen assignment (Week 9).** `data/processed/06_plantvillage_frozen_split.csv` assigns every retained photo (17,066) to train or validation by class-scoped group (3,364 groups), seed 42, built by `src/06_freeze_plantvillage_split.py`. Sizes: 13,734 train and 3,332 validation, about 20% validation per class (mosaic virus: 373 train, 0 validation). Sizes and per-class counts are in `data/processed/06_plantvillage_split_summary.json`. The assignment is frozen and is not changed for later runs.
- **PlantDoc: test only, closed.** It is never used for training, hyperparameters, thresholds, or the colour-versus-segmented setting. Model selection uses the PlantVillage validation split only. The 71 retained images from the official PlantDoc test folder are scored once, at the end.
- **Same assignment everywhere.** Colour and segmented images, B0, B1 and the CNN all use the same split file and the same PlantDoc test images. No model sees a different split.
- **Tomato mosaic virus.** All 373 images form one capture group, so a group split cannot put the class on both sides. The whole class goes into training, so validation has 9 classes and mosaic virus has no in-domain score. The lab-to-field gap is reported per class and as a macro-F1 difference over those 9 classes; mosaic virus gets its PlantDoc score only. The headline PlantDoc macro-F1 averages all 10 classes.

## 3. One metric

**Macro-F1 on the closed PlantDoc test set**, the 71 retained images from the official PlantDoc test folder (5 to 10 per class), with 95% bootstrap confidence intervals. The other 797 cleaned PlantDoc images are reported as a secondary external view, never as the headline. The classes are imbalanced: in PlantVillage the largest class is about 14 times the smallest, and the cleaned PlantDoc classes range from 52 to 132 images (868 in total). Accuracy would let large classes dominate and hide failures on small ones such as mosaic virus; macro-F1 gives every class equal weight. The colour and the segmented model are both reported as an experiment, and neither is picked by its PlantDoc score. The lab-to-field gap is the difference in this same metric between PlantVillage validation and the closed PlantDoc test set.

## 4. One open risk

**PlantDoc labels are unverified.** Our cleaning targets duplicate photos and non-photographs; it confirms no diagnosis. The PlantDoc authors warn of wrongly labelled images and that tomato bacterial spot and Septoria look alike (Singh et al., 2020). Wrong test labels lower every model's measured macro-F1, which makes the lab-to-field gap look larger and blurs the B1-versus-CNN difference.

The risk stays open until the label review is done:

- **Sample:** 200 of the 868 retained images, stratified by class and original split, with at least 10 images per shared class overall and every available image in any split stratum smaller than 10.
- **Reviewers:** Armin Memisevic and Muhammed Pasic review independently, without seeing the original labels. Emin Hadziabdic prepares the sample and adjudicates disagreements.
- **Agreement:** percent agreement and Cohen's kappa over three outcomes (correct, wrong, unusable), with a bootstrap confidence interval. Kappa is computed before adjudication. Kappa below 0.40 means the labels are too unstable for a confident per-class claim and the result is reported as inconclusive.
- **Evaluation:** the headline macro-F1 is on the closed PlantDoc test set. As a secondary analysis of label noise, macro-F1 is also reported on the full cleaned 868 and on the subset both reviewers agree is correct. The difference is evidence about label noise, not proof, because the agreed subset may also be easier.

- **Six missed pairs.** The 868 count includes 6 missed near-duplicate pairs (12 photos) listed in `data/processed/04_plantdoc_missed_duplicate_candidates.csv`. Applying the cleaning rule would remove 10 train-side photos (4 conflicting-label pairs lose both copies, 2 same-label pairs lose one), leaving 858 photos. The closed test count (71) would not change. The pairs stay in the count as open work, stated here and in `docs/raw/08_week9_response.md`.
- **First batch (Week 9).** A blind first batch of 50 photos (5 per class, seed 42) is reviewed in `data/processed/04_plantdoc_label_review_batch1.csv`, with renamed copies shared on Drive (not kept in this repository). The label key is kept separate for the adjudicator. Both reviewers completed all 50 photos: agreement 84.0% (42 of 50), Cohen's kappa 0.6721 before adjudication. The 8 disagreements were adjudicated by Emin Hadziabdic.

**Sources:** Noyan (2022), https://arxiv.org/abs/2206.04374. Singh et al. (2020), https://doi.org/10.1145/3371158.3371196.
