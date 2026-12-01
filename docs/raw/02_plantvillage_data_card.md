# Data card - PlantVillage (primary dataset)

| Field | Value |
|---|---|
| Name | PlantVillage, colour images (`raw/color`); we use the 10 tomato and potato classes that PlantDoc also has |
| Link | https://github.com/spMohanty/PlantVillage-Dataset (original release), audited at commit `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a` |
| Creator and purpose | David P. Hughes and Marcel Salathé (PlantVillage). An open-access set of expert-curated images of healthy and infected leaves, released to enable the development of mobile disease diagnostics. Dataset paper: https://arxiv.org/abs/1511.08060. Benchmark paper: Mohanty, Hughes and Salathé (2016), https://doi.org/10.3389/fpls.2016.01419 |
| Size | Colour folder: 54,305 images in 38 classes (the paper reports 54,306). Our 10 classes: 17,080 images, all 256 x 256 px; 17,066 after cleaning |
| Target | The class (crop and disease, or healthy), given by the folder name |
| License | CC BY-SA 3.0, declared in the repository's `README_HF.md` (the dataset card of the official Hugging Face mirror `mohanty/PlantVillage`). The repository itself has no LICENSE file. Course use is allowed with attribution. ShareAlike applies to any image set we derive and publish. We do not store images in our repository |
| Role in LeafShift | Training data and in-domain validation set |

## Our 10 classes

| Class | Folder | Images | After cleaning |
|---|---|---:|---:|
| Tomato healthy | `Tomato___healthy` | 1,591 | 1,585 |
| Tomato bacterial spot | `Tomato___Bacterial_spot` | 2,127 | 2,127 |
| Tomato early blight | `Tomato___Early_blight` | 1,000 | 1,000 |
| Tomato late blight | `Tomato___Late_blight` | 1,909 | 1,901 |
| Tomato leaf mold | `Tomato___Leaf_Mold` | 952 | 952 |
| Tomato Septoria leaf spot | `Tomato___Septoria_leaf_spot` | 1,771 | 1,771 |
| Tomato mosaic virus | `Tomato___Tomato_mosaic_virus` | 373 | 373 |
| Tomato yellow leaf curl virus | `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | 5,357 | 5,357 |
| Potato early blight | `Potato___Early_blight` | 1,000 | 1,000 |
| Potato late blight | `Potato___Late_blight` | 1,000 | 1,000 |
| **Total** | | **17,080** | **17,066** |

Potato healthy (152 images) is not used, because PlantDoc has no healthy potato class.

## Quality issues

- **Missing or unreadable files:** none; all 17,080 files open.
- **Imbalance:** 5,357 images (tomato yellow leaf curl virus) against 373 (tomato mosaic virus), about 14.4x.
- **Duplicates:** 14 groups of byte-identical files (8 in tomato late blight, 6 in tomato healthy), 28 images in total, all with matching labels. One copy per group is excluded, leaving 17,066. Perceptual hashing found 61 pairs in total; the 47 non-identical pairs were reviewed by eye: 30 show the same leaf, 9 possibly show the same leaf, and 8 show different leaves, including one pair that crosses classes. The review is in `data/processed/02_plantvillage_duplicate_review.csv`.
- **Same leaf in several images:** the published leaf maps assign 11,735 of our images to 2,935 leaves, so a random split would leak. In those maps almost every leaf appears in 4 images.
- **Bias:** uniform lab backgrounds and capture conditions per class (Noyan, 2022).
- **Labels:** assigned by the dataset creators; not independently checked by us.

## Grouped split manifest

Every image has a row in `data/processed/03_plantvillage_leaf_groups.csv` with a `split_group_id`. A grouped split keeps all rows with the same ID on one side.

| Group source | Images | What it means |
|---|---:|---|
| Published leaf map | 11,735 | The image matches an entry in the published per-class leaf maps. |
| Published map, renamed copy match | 1 | The map entry carries a "conflicted copy" suffix; the image matches after removing it. |
| Filename leaf series | 1,038 | The filename carries a greenhouse leaf number, such as `GHLB_PS Leaf 17 Day 9`. |
| Capture series only | 4,304 | No individual leaf ID; the capture-series prefix is used as a conservative group. |
| Unknown provenance | 2 | Two images with no usable leaf, series or capture tag; kept in one placeholder group. |

The manifest has 3,362 unique `split_group_id` values covering 17,080 rows. Two filename IDs (`filename:gh_hl:170` and `filename:gh_hl:173`) are reused by a healthy and a late blight image, so the per-class total is 3,364 group assignments. The reuse only places two extra images together; it never separates copies of one leaf. The per-class coverage table counts leaf IDs within each class, so the reused IDs appear in both rows: its `leaf_ids` column sums to 3,468 while the manifest has 3,466 unique values.

All 373 tomato mosaic virus images belong to one capture group. The class therefore cannot be placed on both sides of a group split. It goes entirely into training, the validation split has 9 classes, and its in-domain score is reported as unavailable. PlantDoc remains the final test set and covers all 10 classes.

## Sensitive content

Photos of single leaves; no personal, confidential or restricted data.

## Why it fits

It contains all 10 of our classes, with 373 to 5,357 images each, which is enough to train a CNN. It is also the lab dataset whose transfer to field photos our project measures (Mohanty et al., 2016).
