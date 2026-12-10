# Week 9 response - LeafShift

| Field | Value |
|---|---|
| Project | LeafShift: lab-to-field gap in tomato and potato leaf disease recognition |
| Team | Muhammed Pasic, Emin Hadziabdic, Armin Memisevic |
| Data mark | Confirmed |
| Baseline check | `docs/Week_08_Baseline_Check_LeafShift.docx` |
| Four answers | `docs/Week_08_Four_Answers_LeafShift.docx` |

## 1. Frozen PlantVillage split

The assignment is frozen and is not changed for later runs.

- **File:** `data/processed/06_plantvillage_frozen_split.csv` (17,066 retained photos with `split` = train or validation). Sizes: `data/processed/06_plantvillage_split_summary.json`. Script: `src/06_freeze_plantvillage_split.py`.
- **Seed:** 42.
- **Unit:** class-scoped split group (`class_folder`, `split_group_id`), 3,364 groups. No group is on both sides (checked in the script and in `notebooks/02_baselines_b0_b1.ipynb`).
- **Rule:** per class, groups shuffled with seed 42 are added to validation while they fit within the 20% class target. Groups that do not fit stay in training. This keeps the largest capture-series groups (for example 2,619 yellow leaf curl photos in one group) in training, because one such group alone is bigger than the validation target for its class.
- **Sizes:** 13,734 train and 3,332 validation. Validation has 9 classes. All 373 mosaic virus photos stay in training, so mosaic virus has no in-domain score.

| Class | Train | Validation |
|---|---:|---:|
| Tomato healthy | 1,268 | 317 |
| Tomato bacterial spot | 1,703 | 424 |
| Tomato early blight | 800 | 200 |
| Tomato late blight | 1,521 | 380 |
| Tomato leaf mold | 764 | 188 |
| Tomato Septoria leaf spot | 1,419 | 352 |
| Tomato mosaic virus | 373 | 0 |
| Tomato yellow leaf curl virus | 4,286 | 1,071 |
| Potato early blight | 800 | 200 |
| Potato late blight | 800 | 200 |
| **Total** | **13,734** | **3,332** |

## 2. Six missed near-duplicate pairs: stated, not removed

The headline count of 868 cleaned PlantDoc photos includes the 6 missed pairs (12 photos) in `data/processed/04_plantdoc_missed_duplicate_candidates.csv`.

Applying the documented cleaning rule to these pairs would remove 10 train-side photos: 4 conflicting-label pairs lose both copies (8 photos) and 2 same-label pairs lose one copy each (2 photos). Removed per class: potato early blight 4, tomato early blight 3, tomato bacterial spot 1, potato late blight 1, tomato Septoria leaf spot 1. The retained set would fall from 868 to 858 (train side 797 to 787). The closed test count would not change (71), because all 6 pairs are in the original train folder.

The pairs stay in the 868 as open work, stated here and in the four answers. Headline counts in the repository and in the Week 6 handout therefore stay at 868, with the full statement in this response.

## 3. Label review: first batch reviewed, agreement reported

- **First batch:** 50 photos, 5 per class, drawn with seed 42 by `src/07_prepare_label_review_batch.py` from the 868 cleaned photos. This batch is part of the planned 200-photo review.
- **Blind sheet:** `data/processed/04_plantdoc_label_review_batch1.csv` lists blind ids (`LR-001.jpg` and so on) and is completed for batch 1 (50 of 50 rows in both reviewer columns). The sheet has no labels and no class names. The renamed photo copies are shared with reviewers on Drive and are not kept in this repository.
- **Key:** `data/processed/04_plantdoc_label_review_batch1_key.csv` links each blind id to its source photo and class. It is for the adjudicator only and is not given to the reviewers.
- **Reference exemplars:** reviewers study a labeled contact sheet (one PlantVillage train example per class) shared on Drive with the review files, before reviewing, then review the blind batch without the key. The exemplar list is not kept in this repository. Reviewers are computer science students without agronomy training, so they match symptom patterns visually against the contact sheet. In batch 1, no reviewer used `unusable`; unclear cases were coded `wrong` with a short note. This limit is stated in the final report.
- **Review files on Drive:** reviewers received the contact sheet, the 50 blind photos, and a copy of `data/processed/04_plantdoc_label_review_batch1.csv` on Drive, with typing instructions (Drive copy of `WHAT_TO_TYPE_IN_CSV.md`). Each reviewer made a personal copy and filled only their own outcome column. Both judged the same 50 photos independently. The Drive file used named columns (`armin_outcome`, `muhammed_outcome`, `emin_adjudicated_outcome`); the coordinator merged it into the repository sheet as `reviewer1_outcome` (Armin Memisevic) and `reviewer2_outcome` (Muhammed Pasic), keeping both notes. Agreement is scored from the two reviewer columns with `src/07_prepare_label_review_batch.py`. The key file stays in this repository and is not shared with reviewers.
- **Reviewers:** Armin Memisevic and Muhammed Pasic review independently. Emin Hadziabdic adjudicates.
- **Agreement so far:** Both reviewers completed all 50 photos. Armin Memisevic: correct 20, wrong 30. Muhammed Pasic: correct 22, wrong 28. No reviewer used `unusable` in batch 1; unclear or unusable-looking photos were coded `wrong` with a note. Agreement before adjudication: 42 of 50 rows agree (84.0%), Cohen's kappa 0.6721. This is above the 0.40 line, so by the team rule the batch result is not inconclusive. The 8 disagreements were adjudicated by Emin Hadziabdic (6 correct, 2 wrong after normalizing `correct (septoria)` to `correct`; the original note is kept in the sheet). Limitation: Muhammed Pasic left notes empty on agreed rows, so a matched-class check against the original labels is complete only where notes are present; outcome agreement is complete for all 50 rows.

## 4. Baseline rows on validation (comparison file)

`notebooks/02_baselines_b0_b1.ipynb` runs B0 and B1 end to end on the frozen split. It does not open PlantDoc. Two CNN rows now exist and are reported in the CNN results note: color macro-F1 0.9884 (30 errors) and segmented macro-F1 0.9706 (79 errors) on the same validation rows, with difference intervals against B1 of [0.2464, 0.2798] and [0.2279, 0.2603].

Run command (about 20 minutes on the team PC; most of it is the SVM fit):

```bash
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_baselines_b0_b1.ipynb --ExecutePreprocessor.timeout=3600
```

| Model | Macro-F1 on PlantVillage validation (9 classes) | 95% interval |
|---|---:|---:|
| B0 majority class (tomato yellow leaf curl virus) | 0.0541 | [0.0521, 0.0561] |
| CNN color (ResNet18) | 0.9884 | difference vs B1 [0.2464, 0.2798] |
| CNN segmented (ResNet18) | 0.9706 | difference vs B1 [0.2279, 0.2603] |
| B1 HOG + HSV histogram + linear SVM | 0.7263 | [0.7090, 0.7422] |
| Difference (B1-B0) | 0.6722 | [0.6545, 0.6887] |

The difference interval excludes 0, so B1 beats B0 on validation by more than bootstrap uncertainty. Per-class F1 is weakest for tomato early blight (0.3555) and tomato late blight (0.5420). The most common error is tomato late blight predicted as tomato early blight (61 validation photos). Full per-class values, five opened error cases and runtimes are recorded in the notebook outputs. Per-photo predictions are in `data/processed/06_baseline_validation_predictions.csv` (3,332 rows). The JSON summary files are local working outputs and are not committed; the same key numbers are in this response.

The notebook was also run from a fresh copy of the repository in a new folder (data checkouts copied in at the pinned commits, because images are not stored in git). Scores, intervals and all 3,332 predictions were identical. Only runtimes differed.

PlantDoc stays closed: the headline macro-F1 on the 71-photo closed test is scored once at the end. Color and segmented CNN runs will both be reported as an experiment, and neither will be picked by its PlantDoc score.

## Files

| File | Use |
|---|---|
| `src/06_freeze_plantvillage_split.py` | Freeze the grouped split (seed 42) |
| `src/07_prepare_label_review_batch.py` | Prepare blind batch 1, then score agreement when filled |
| `notebooks/02_baselines_b0_b1.ipynb` | B0/B1 run on frozen validation split, with error cases |
| `data/processed/06_plantvillage_frozen_split.csv` | Frozen train/validation assignment |
| `data/processed/06_plantvillage_split_summary.json` | Split sizes, seed and rule (local summary, not committed) |
| `data/processed/06_baseline_b0_b1_summary.json` | B0/B1 scores, intervals, error cases, runtimes (local summary, not committed) |
| `data/processed/06_baseline_validation_predictions.csv` | Per-photo B0/B1 predictions on validation |
| `data/processed/04_plantdoc_label_review_batch1.csv` | Blind sheet, batch 1 completed (50 rows, both reviewers) |
| `data/processed/04_plantdoc_label_review_batch1_key.csv` | Coordinator key (not for reviewers) |
| `docs/raw/10_cnn_results.md` | CNN validation results, abstention thresholds and Grad-CAM border ratios |
