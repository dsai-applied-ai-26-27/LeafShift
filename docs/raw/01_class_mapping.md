# LeafShift class mapping and post-cleaning counts

This is the required class-mapping table from the Week 3 feedback, updated for the Week 7 feedback. It covers the 10 shared tomato and potato classes, the counts before and after cleaning, the PlantVillage duplicate check, the tomato mosaic virus decision, and the PlantDoc label-review plan.

## Final class mapping

| Shared class | PlantVillage folder | PlantDoc folder | PlantVillage raw | PlantVillage retained | PlantDoc raw | PlantDoc retained |
|---|---|---|---:|---:|---:|---:|
| Tomato healthy | `Tomato___healthy` | `Tomato leaf` | 1,591 | 1,585 | 63 | 62 |
| Tomato bacterial spot | `Tomato___Bacterial_spot` | `Tomato leaf bacterial spot` | 2,127 | 2,127 | 110 | 101 |
| Tomato early blight | `Tomato___Early_blight` | `Tomato Early blight leaf` | 1,000 | 1,000 | 88 | 73 |
| Tomato late blight | `Tomato___Late_blight` | `Tomato leaf late blight` | 1,909 | 1,901 | 111 | 100 |
| Tomato leaf mold | `Tomato___Leaf_Mold` | `Tomato mold leaf` | 952 | 952 | 91 | 87 |
| Tomato Septoria leaf spot | `Tomato___Septoria_leaf_spot` | `Tomato Septoria leaf spot` | 1,771 | 1,771 | 151 | 132 |
| Tomato mosaic virus | `Tomato___Tomato_mosaic_virus` | `Tomato leaf mosaic virus` | 373 | 373 | 54 | 52 |
| Tomato yellow leaf curl virus | `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | `Tomato leaf yellow virus` | 5,357 | 5,357 | 76 | 68 |
| Potato early blight | `Potato___Early_blight` | `Potato leaf early blight` | 1,000 | 1,000 | 117 | 101 |
| Potato late blight | `Potato___Late_blight` | `Potato leaf late blight` | 1,000 | 1,000 | 105 | 92 |
| **Total** | | | **17,080** | **17,066** | **966** | **868** |

PlantVillage counts exclude 14 extra copies of byte-identical images. Grouping defines the frozen split (see below) and does not remove additional images from the table.

PlantDoc counts pool the original train and test folders. The official test folder holds 85 of the 966 raw images and 71 of the 868 retained images. The cleaned set has 797 training images and 71 test images.

## PlantVillage duplicate check

- **Byte-identical files:** 14 groups, 28 images, all with matching labels: 8 groups in tomato late blight and 6 in tomato healthy. One copy per group is excluded, leaving 17,066 images. Every exclusion is listed in `data/processed/02_plantvillage_exclusions.csv`.
- **Perceptual hash (distance 4 or less):** 61 pairs, including the 14 byte-identical pairs. All 47 other pairs were reviewed by eye: 30 show the same leaf, 9 possibly show the same leaf, and 8 show different leaves, including the one pair that crosses classes. The 61 pairs are in `data/processed/02_plantvillage_duplicate_review.csv`.
- **Grouped splitting:** same-leaf and possible same-leaf pairs are kept but placed in the same split group, so they cannot end up on different sides of a split.

## PlantDoc cleaning

The rule: if the copies of one source photo carry different labels, every copy is excluded, because the correct diagnosis is unresolved. If the copies carry the same label, the highest-resolution copy is kept, preferring the official test copy on ties.

- **Duplicate review:** 8 byte-identical groups and 49 perceptual-hash pairs produced 45 groups of repeated source photos.
- **Conflicting labels:** all copies in 26 groups were excluded.
- **Same labels:** 19 groups kept one representative. In one of those groups (`PD-010`, tomato yellow leaf curl virus), the representative was later excluded as a non-photograph (`NP-019`), so 18 groups now keep an image.
- **Totals:** 73 duplicate images and 25 non-photographs are excluded, 98 in total. The retained manifest holds 868 images: 966 - 73 - 25.
- **Reviewed records:** every decision is in `data/processed/04_plantdoc_cleaning_log.csv` with its reason and reviewer. The log has 117 decision rows over 116 unique images because the representative of `PD-010` has both a duplicate-stage decision (retain) and a non-photo-stage decision (exclude). The final manifest applies the later decision.

**Non-photographs (applied 2026-11-29).** The 25 images are presentation slides, title cards, covers with title text, one labeled figure grid and one botanical drawing. All 25 were viewed and excluded under one rule: slides, title cards, covers with title text, figure grids and drawings are not field photographs. Three of them (`NP-001`, `NP-004`, `NP-010`) are real leaf photos with a large title banner; they follow the same rule. Exclusions per class: tomato Septoria 7, tomato early blight 3, tomato bacterial spot 4, tomato yellow leaf curl virus 4, tomato leaf mold 3, tomato healthy 1, tomato mosaic virus 1, potato early blight 1, potato late blight 1, tomato late blight 0. Nineteen were in the original train folder and 6 in the test folder. Every exclusion is in `data/processed/04_plantdoc_nonphoto_candidates.csv` and in the cleaning log under `NP-001` to `NP-025`.

**Open issue: near-duplicates the rule missed.** The perceptual-hash rule (distance 4 or less) can miss copies that were cropped, rescaled or watermarked. A later check, not a systematic search, found 6 more pairs at distances 6 to 14 (5 confirmed by eye as the same source photo, 1 likely). They are listed in `data/processed/04_plantdoc_missed_duplicate_candidates.csv` and are still in the manifest and in the counts. Under the documented rule, 4 pairs would lose both copies (conflicting labels) and 2 would lose one copy. If all 6 are confirmed and resolved, the manifest falls from 868 to 858 images (10 images). Other missed pairs may exist. This is unresolved.

## Tomato mosaic virus decision

All 373 PlantVillage tomato mosaic virus images belong to one capture series, so a group split cannot put this class on both sides of a train/validation split.

**Decision (Week 7 feedback, point 1).** All 373 mosaic images stay entirely in the training set. The validation split therefore has 9 classes, and the in-domain PlantVillage score for tomato mosaic virus is reported as **unavailable**. The lab-to-field gap is shown per class and as a macro-F1 difference over the 9 classes that have a validation score. Mosaic virus gets its PlantDoc score only, and the headline PlantDoc macro-F1 averages all 10 classes. PlantDoc is the final test set and is not affected by this choice. The grouping manifest is `data/processed/03_plantvillage_leaf_groups.csv`. The train/validation assignment is now frozen in `data/processed/06_plantvillage_frozen_split.csv` (seed 42, built by `src/06_freeze_plantvillage_split.py`): 13,734 train and 3,332 validation photos. See `docs/raw/08_week9_response.md`.

## PlantDoc label-review plan

The duplicate and non-photo cleaning does not confirm any diagnosis. The label review is the next step and is specified here so the method is fixed before it starts. Status at 10 December 2026: batch 1 (50 photos) is reviewed and adjudicated, with agreement 84.0 percent and kappa 0.6721 before adjudication. The remaining photos toward the planned 200 stay open.

- **Sample:** 200 of the 868 retained images, stratified by class and by original split, with at least 10 images per shared class overall and every available image in any split stratum smaller than 10. This is about 23% of the cleaned set and gives every class a usable per-class estimate.
- **Reviewers:** two team members review independently: Armin Memisevic and Muhammed Pasic. Emin Hadziabdic prepares the random sample, removes the original labels from the review sheet, and adjudicates disagreements after both reviewers have recorded their independent decisions.
- **Labels:** each reviewer assigns one of three outcomes: correct (one disease, label confirmed), wrong (the image shows another class, another crop, or several diseases), or unusable (no usable leaf or symptom evidence).
- **Agreement:** report percent agreement and Cohen's kappa for the two reviewers over the three outcomes, with a bootstrap confidence interval. Kappa is computed before adjudication. A kappa below 0.40 means the labels are too unstable for a confident per-class claim and the result is reported as inconclusive.
- **Evaluation:** the headline macro-F1 is reported on the closed 71-image PlantDoc test set. As a secondary analysis of label noise, macro-F1 is also reported on the full cleaned 868 and on the subset both reviewers agree is correct. The difference is evidence about label noise, not proof, because the agreed subset may also be easier. Pre-label and post-adjudication decisions are stored per image.

## Files and how to apply them

| File | Use |
|---|---|
| `data/processed/05_class_mapping.csv` | Exact folder mapping, pre- and post-cleaning counts, and PlantVillage group coverage by class. |
| `data/processed/04_plantdoc_clean_manifest.csv` | The 868 retained PlantDoc images and their source labels. Use `windows_path` for the numbered extraction from `src/00_fix_plantdoc.py` and `original_path` for the upstream Linux checkout. Paths are relative to `data/PlantDoc-Dataset`. |
| `data/processed/04_plantdoc_cleaning_log.csv` | One row per review decision, with the stage, decision, reason and reviewer. |
| `data/processed/04_plantdoc_review.csv` | One row per PlantDoc image in the 10 classes (966), with the final keep or exclude decision. |
| `data/processed/04_plantdoc_nonphoto_candidates.csv` | The 25 non-photographs, with their exclusion status. |
| `data/processed/04_plantdoc_missed_duplicate_candidates.csv` | 6 near-duplicate pairs found after the cleaning rule; unresolved. |
| `data/processed/04_plantdoc_duplicate_pairs.csv` | The 49 candidate pairs, distances and visual decisions. The same group ID can appear in several pairs. |
| `data/processed/02_plantvillage_duplicate_review.csv` | All 61 candidate pairs and review results. The one cross-class hit was visually distinct. |
| `data/processed/03_plantvillage_leaf_groups.csv` | One row per PlantVillage image relative to `raw/color`. Filter to `action=retain` and use `split_group_id` to keep related rows together. |

## PlantVillage grouping and remaining limitation

Published maps identify 11,735 rows directly. One additional image matched a published map entry after removing a conflicted-copy suffix. Another 1,038 images have greenhouse leaf-series IDs inferred from their filenames. The greenhouse rule groups angle suffixes and repeated observation days with the same base leaf number. The longer GHLB2 camera sequence is kept with its greenhouse series because overlap with numbered leaves cannot be ruled out. Visually confirmed and uncertain same-leaf candidates were also joined into the same split group.

The remaining 4,306 images have no verified individual leaf ID. Of those, 4,304 have a capture-series prefix and two have unresolved provenance. The manifest assigns conservative split groups to them and leaves `leaf_id` blank. For the two unresolved files, a shared placeholder group preserves their unresolved status. The grouping cannot establish whether they overlap with other groups. The manifest has 3,362 unique split groups.

## Source revisions

- PlantVillage color images: https://github.com/spMohanty/PlantVillage-Dataset/tree/7f7ecc7e1eaca78107e3affe7cb5abd9427e139a
- PlantDoc: https://github.com/pratikkayal/PlantDoc-Dataset/tree/5467f6012d78d1c446145d5f582da6096f852ae8
- Published PlantVillage leaf maps: https://github.com/salathegroup/plantvillage_deeplearning_paper_dataset/tree/97664b03183427f3190489764e5f1c2929cd25ac/leaf_grouping/filtered_leafmaps

## Backup dataset verification

The version 1 download of [Tomato leaf diseases](https://data.mendeley.com/datasets/93h9p62kg4/1) contains 2,627 JPEG files in 10 folders. All decoded successfully. The publisher's description also lists 32 uncategorized images that are absent from the downloaded archive. `data/processed/05_backup_dataset_counts.csv` records the verified per-folder counts. The five matching classes total 915 images. The 394 images labeled Tomato Leaf Curl Virus are outside the fallback because the label does not establish a match with Tomato Yellow Leaf Curl Virus.

Version 1 archive SHA-256: `9d45c4063f796ce85afe312028c40ea9f2f5efc5f14fd33c52d5bbaee430c2cf`
