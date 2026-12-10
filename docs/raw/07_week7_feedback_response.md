# Week 7 response to the Week 3 and Week 7 feedback

> Status note (10 December 2026): the split is frozen, B0 and B1 have run on validation (0.0541 and 0.7263), and both CNNs have run on validation (color 0.9884, segmented 0.9706) with Grad-CAM diagnostics. The closed PlantDoc test set has not been scored. See `08_week9_response.md` and `10_cnn_results.md`. The open items below describe the Week 7 position and are kept unchanged as the dated Week 7 record.

| Field | Value |
|---|---|
| Project | LeafShift: lab-to-field gap in tomato and potato leaf disease recognition |
| Team | Muhammed Pasic, Emin Hadziabdic, Armin Memisevic |
| Main submission | `docs/Week_06_Handout_LeafShift.docx` |
| Data mark | Confirmed |

## Summary

The accepted parts of the proposal are unchanged: the research question, the two baselines (B0 majority class, B1 HOG + HSV histogram + linear SVM), macro-F1 on PlantDoc with bootstrap confidence intervals, the scope, the "uncertain - consult an agronomist" fallback, and the 10 shared classes. No model has been trained yet. The Week 7 meeting marked the data **confirmed**.

The label space remains **10 classes**. An earlier internal draft that dropped to nine classes is withdrawn and is not part of this submission. The final counts are:

| Measure | PlantVillage | PlantDoc |
|---|---:|---:|
| Images in the 10 shared classes | 17,080 | 966 |
| Removed by cleaning | 14 exact duplicate copies | 98 (73 duplicates, 25 non-photographs) |
| Retained | **17,066** | **868** |
| Official test folder | - | 85 raw, **71** retained |

Both datasets come from their original GitHub releases, at audited commits, not from Kaggle mirrors. The final class table, the duplicate check, the tomato mosaic virus decision and the label-review plan are in `docs/raw/01_class_mapping.md`.

## Part 1: Week 3 attention items

### 1. Background bias in PlantVillage

We will show it with Grad-CAM on lab and field images (Selvaraju et al., 2017). We will also train the same model on color and on background-removed (segmented) PlantVillage images, on the same grouped split, and compare both on PlantDoc. Every color image has a segmented counterpart, matched by file stem plus the `_final_masked` suffix.

Noyan (2022) shows that capture bias also affects the leaf itself, so the segmented comparison measures only the background part. Segmented images have a black background while PlantDoc images have natural ones, so the comparison still involves a background change at test time (Ahmad et al., 2023). PlantDoc is never used to choose between color and segmented inputs; both are reported as an experiment, each with its own confidence interval. Details: `docs/raw/05_background_vs_label_noise.md`.

### 2. Leakage inside PlantVillage

We used the original release at commit `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`.

- **Byte-identical files:** 14 groups, 28 images, all with matching labels: 8 groups in tomato late blight and 6 in tomato healthy. One copy per group is excluded, leaving 17,066.
- **Perceptual hashing (distance 4 or less):** 61 pairs, including the 14 byte-identical pairs. Every other pair was reviewed by eye: 30 show the same leaf, 9 possibly show the same leaf, and 8 show different leaves. The one cross-class hit was visually distinct and ruled out.
- **Grouped split:** every image has a row in `data/processed/03_plantvillage_leaf_groups.csv` with a `split_group_id`. Published maps identify 11,735 images and 2,935 leaves; one renamed copy match adds one image. Filename patterns supply leaf-series IDs for another 1,038. The remaining 4,306 have no verified individual leaf ID: 4,304 use a capture-series prefix and 2 have unresolved provenance.
- **Groups:** 3,362 unique split IDs cover 17,080 images. Two filename IDs are reused across classes, so the per-class total is 3,364; the reuse only places two extra images together and never separates copies of one leaf.
- **Tomato mosaic virus:** all 373 images form one capture group, so the class cannot be on both sides of a split. The decision is in Part 2, point 1.

A random split would leak: in the published leaf maps almost every leaf appears in 4 images. The reviewed pairs are checked to be in one split group.

### 3. PlantDoc label noise

The cleaning rule: if the copies of one source photo carry different labels, every copy is excluded, because the correct diagnosis is unresolved. If the copies carry the same label, the highest-resolution copy is kept, preferring the official test copy on ties.

- **Duplicate review:** 49 perceptual-hash pairs form 45 groups of repeated source photos. All copies in 26 conflicting-label groups are excluded. In 19 same-label groups one representative is kept; in one of them (`PD-010`, tomato yellow leaf curl virus) the representative was later excluded as a non-photograph (`NP-019`), so 18 groups now keep an image.
- **Totals:** 73 duplicate images and 25 non-photographs are excluded, 98 in total. The retained manifest holds 868 images: 966 - 73 - 25.
- **Log:** 117 decision rows over 116 unique images, with a stage and a final action. The representative of `PD-010` has a duplicate-stage retain and a non-photo-stage exclude; the final decision is exclude, and the group retains no image.
- **Non-photographs:** presentation slides, title cards, covers with title text, one labeled figure grid and one botanical drawing. Exclusions per class: tomato Septoria 7, tomato early blight 3, tomato bacterial spot 4, tomato yellow leaf curl virus 4, tomato leaf mold 3, tomato healthy 1, tomato mosaic virus 1, potato early blight 1, potato late blight 1, tomato late blight 0.
- **Open issue:** a later check found 6 near-duplicate pairs at distances 6 to 14 that the rule missed. They are listed in `data/processed/04_plantdoc_missed_duplicate_candidates.csv` and are still in the 868. If all are confirmed and resolved, the manifest falls to 858. Other missed pairs may exist.

The label review is the next step and is specified in Part 2, point 3. Files: `data/processed/04_plantdoc_cleaning_log.csv`, `04_plantdoc_clean_manifest.csv`, `04_plantdoc_duplicate_pairs.csv`, `04_plantdoc_nonphoto_candidates.csv`.

### 4. License

We switched to the original sources:

- **PlantVillage:** https://github.com/spMohanty/PlantVillage-Dataset, audited at commit `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`. The repository has no LICENSE file; the dataset card `README_HF.md` (mirrored as `mohanty/PlantVillage` on Hugging Face) declares **CC BY-SA 3.0**.
- **PlantDoc:** https://github.com/pratikkayal/PlantDoc-Dataset, audited at commit `5467f6012d78d1c446145d5f582da6096f852ae8`, **CC BY 4.0** (`LICENSE.txt`).
- **Backup:** Tomato leaf diseases, Mendeley Data, version 1, **CC BY 4.0**.

The Kaggle copies are not used. `emmarex/plantdisease` states "Unknown" and holds 3,208 tomato yellow leaf curl virus images instead of 5,357, so it cannot reproduce the counts. The Kaggle PlantDoc copy renames files and cannot be mapped to the reviewed manifest. No images are stored in our repository.

### 5. README typo

Fixed. The title and problem statement are correct, the repository describes the 10-class task, and the stale counts are gone.

## Part 2: Week 7 attention points

### 1. Tomato mosaic virus decision

All 373 PlantVillage tomato mosaic virus images belong to one capture series, so a group split cannot put this class on both sides of a train/validation split.

**Decision.** All 373 mosaic images stay entirely in the training set. The validation split therefore has 9 classes, and the in-domain PlantVillage score for tomato mosaic virus is reported as **unavailable**. The lab-to-field gap is shown per class and as a macro-F1 difference over the 9 classes that have a validation score. Mosaic virus gets its PlantDoc score only. The headline PlantDoc macro-F1 averages all 10 classes. PlantDoc is the final test set and is not affected by this choice.

This is the first of the two accepted ways to write the decision, not the optimistic alternative. No validation score for mosaic virus is claimed or estimated.

### 2. Non-photograph exclusions and final counts

The rule and the counts are written in `docs/raw/01_class_mapping.md`: 25 non-photographs, 73 duplicate images, 98 exclusions in total, 868 retained, 71 in the official test folder. The per-class distribution is in Part 1, point 3. Every exclusion is in `data/processed/04_plantdoc_nonphoto_candidates.csv` and in the cleaning log under `NP-001` to `NP-025`.

### 3. Label review plan

- **Sample:** 200 of the 868 retained images, stratified by class and original split, with at least 10 images per shared class overall and every available image in any split stratum smaller than 10. This is about 23% of the cleaned set.
- **Reviewers:** two team members review independently: Armin Memisevic and Muhammed Pasic. Emin Hadziabdic prepares the random sample, removes the original labels, and adjudicates disagreements. The third member does not see the other two decisions before recording an adjudication.
- **Outcomes:** correct (one disease, label confirmed), wrong (another class, another crop, or several diseases), or unusable (no usable leaf or symptom evidence).
- **Agreement:** percent agreement and Cohen's kappa over the three outcomes, with a bootstrap confidence interval. Kappa is computed before adjudication. A kappa below 0.40 means the labels are too unstable for a confident per-class claim and the result is reported as inconclusive.
- **Evaluation:** the headline macro-F1 is on the closed PlantDoc test set. As a secondary analysis of label noise, macro-F1 is also reported on the full cleaned 868 and on the subset both reviewers agree is correct. The difference is evidence about label noise, not proof, because the agreed subset may also be easier. Pre-label and post-adjudication decisions are stored per image.

### 4. DOCX matrix corruption

The handout matrix has been checked in the submitted file: one header row and five source rows, 6 columns, no duplicated last column, no repeated row, no empty cells, and no tracked changes in the document XML. Section 5 now records the Week 7 mark as confirmed (selected in Week 7). The clean file is resubmitted as `docs/Week_06_Handout_LeafShift.docx`.

### 5. Four-answer sheet

`docs/raw/06_four_answer_sheet.md` answers the four questions directly. It includes why beating B1 is meaningful (B1 is the cheap alternative; a CNN that does not beat it on PlantDoc has bought no field robustness; a win requires the 95% interval of the macro-F1 difference to exclude 0) and the split rule (grouped by `split_group_id`, PlantDoc test only and closed, same assignment for color, segmented, B0, B1 and the CNN, mosaic virus training-only).

### 6. PlantDoc test closed

PlantDoc is never used for training, hyperparameters, thresholds, or the color-versus-segmented setting. Model selection uses the PlantVillage validation split only. The 71 retained images from the official PlantDoc test folder are scored once, at the end. The color and segmented models are both reported as an experiment, each with its own score and interval; neither is selected by its PlantDoc score.

## Required change from Week 3

The class-mapping table for the 10 classes, with counts before and after cleaning, is in `docs/raw/01_class_mapping.md` and `data/processed/05_class_mapping.csv`.

| Dataset | Before | Removed | Retained |
|---|---:|---:|---:|
| PlantVillage | 17,080 | 14 | 17,066 |
| PlantDoc | 966 | 98 | 868 |

The PlantVillage duplicate check is summarized in Part 1, point 2: 14 byte-identical groups, 61 perceptual-hash pairs, all non-identical pairs reviewed by eye, and a split group for every image.

## Also due in Week 7

| Item | File |
|---|---|
| Literature matrix (5 sources) | `docs/raw/00_literature_matrix.md` |
| Data cards for PlantVillage, PlantDoc and the backup dataset | `docs/raw/02_plantvillage_data_card.md`, `docs/raw/03_plantdoc_data_card.md`, `docs/raw/04_backup_data_card.md` |
| Data-loading and quality notebook | `notebooks/01_data_exploration_and_quality.ipynb` |
| First idea for separating a background-caused drop from a label-noise-caused drop | `docs/raw/05_background_vs_label_noise.md` |
| Four-answer sheet | `docs/raw/06_four_answer_sheet.md` |
| Reproducible audit and cleaning scripts | `src/00_fix_plantdoc.py` to `src/05_class_mapping.py` |

## Verification evidence

| Check | Result |
|---|---|
| PlantVillage images in the 10 classes | 17,080, all readable, all 256 x 256 |
| PlantVillage byte-identical groups | 14 groups, 28 images, 8 late blight and 6 healthy |
| PlantVillage perceptual-hash pairs | 61 pairs (14 at 0, 7 at 2, 40 at 4), all reviewed |
| PlantVillage retained | 17,066 |
| Leaf grouping rows | 17,080, with 3,362 unique split IDs |
| PlantDoc images in the 10 classes | 966, all readable, 85 in the official test folder |
| PlantDoc duplicate groups | 45 groups from 49 pairs, 73 images excluded |
| PlantDoc non-photographs | 25 images excluded |
| PlantDoc retained | 868, of which 71 in the official test folder |
| Audited commits | PlantVillage `7f7ecc7`, PlantDoc `5467f60`, leaf maps `97664b0` |

All counts above were recomputed from the audited checkouts during this submission. The scripts and the notebook reproduce them.

## Open items

- The label review has not been run yet. The plan is fixed in Part 2, point 3.
- Six near-duplicate PlantDoc pairs found after the cleaning rule remain unresolved. If confirmed, up to 10 more images would leave the 868.
- No model has been trained. The baseline and CNN experiments start after Week 7.

## Next phase

The next phase starts with the grouped PlantVillage split, B0 and B1, the ImageNet-pretrained CNN, and the color-versus-segmented comparison. Every result is reported on PlantVillage validation and on the closed PlantDoc test, with 95% bootstrap confidence intervals and the lab-to-field gap in the same metric.
