# Data card - PlantDoc (external test set)

| Field | Value |
|---|---|
| Name | PlantDoc (classification images) |
| Link | https://github.com/pratikkayal/PlantDoc-Dataset, audited at commit `5467f6012d78d1c446145d5f582da6096f852ae8`. Paper: Singh et al. (2020), https://doi.org/10.1145/3371158.3371196 |
| Creator and purpose | Singh, Jain, Jain, Kayal, Kumawat and Batra (IIT Gandhinagar). A dataset of plant disease images taken outside the lab, scraped from Google Images and Ecosia and labeled by the authors |
| Size | Repository: 2,578 images in 28 class folders (train 2,342, test 236); the paper reports 2,598 images and 27 classes. Our 10 classes: 966 images, 85 of them in the official test folder; 868 retained, 71 of them in the official test folder |
| Target | The class given by the folder name, mapped to our 10 PlantVillage classes. `Tomato leaf` is read as healthy tomato and `Tomato leaf yellow virus` as tomato yellow leaf curl virus |
| License | CC BY 4.0 (`LICENSE.txt` of the repository). Course use is allowed with attribution. The images come from the web and some carry their owners' watermarks, so we use them only for evaluation and do not redistribute them |
| Role in LeafShift | External test set only; never used for training or model selection |

## Our 10 classes

| Class | Folder | Images | After cleaning |
|---|---|---:|---:|
| Tomato healthy | `Tomato leaf` | 63 | 62 |
| Tomato bacterial spot | `Tomato leaf bacterial spot` | 110 | 101 |
| Tomato early blight | `Tomato Early blight leaf` | 88 | 73 |
| Tomato late blight | `Tomato leaf late blight` | 111 | 100 |
| Tomato leaf mold | `Tomato mold leaf` | 91 | 87 |
| Tomato Septoria leaf spot | `Tomato Septoria leaf spot` | 151 | 132 |
| Tomato mosaic virus | `Tomato leaf mosaic virus` | 54 | 52 |
| Tomato yellow leaf curl virus | `Tomato leaf yellow virus` | 76 | 68 |
| Potato early blight | `Potato leaf early blight` | 117 | 101 |
| Potato late blight | `Potato leaf late blight` | 105 | 92 |
| **Total** | | **966** | **868** |

The counts pool the train and test folders. The official test folder holds 85 of the 966 raw images and 71 of the 868 retained images. The cleaned set has 797 training images and 71 test images.

## Cleaning rule

**Duplicates.** Byte-identical files and perceptual-hash pairs were reviewed by eye. If the copies of a photo carry different labels, every copy is excluded, because the correct diagnosis is unresolved. If they carry the same label, the highest-resolution copy is kept, preferring the official test copy on ties.

Result: 49 pairs form 45 groups of repeated source photos. In the 26 groups whose copies carry different labels, every copy is excluded. In the 19 same-label groups, one representative is kept. One of those representatives (`PD-010`, tomato yellow leaf curl virus) was later excluded as a non-photograph (`NP-019`), so 18 groups now keep an image. The duplicate stage excludes 73 images.

**Non-photographs (applied 2026-11-29).** The 25 remaining non-photographs are presentation slides, title cards, covers with title text, one labeled figure grid and one botanical drawing. All 25 were viewed and excluded under one rule: slides, title cards, covers with title text, figure grids and drawings are not field photographs. Three of them (`NP-001`, `NP-004`, `NP-010`) are real leaf photos with a large title banner; they follow the same rule. Watermarks, captions and photo collages are kept. Exclusions per class: tomato Septoria 7, tomato early blight 3, tomato bacterial spot 4, tomato yellow leaf curl virus 4, tomato leaf mold 3, tomato healthy 1, tomato mosaic virus 1, potato early blight 1, potato late blight 1, tomato late blight 0. Nineteen were in the original train folder and 6 in the test folder.

**Totals.** 966 - 73 duplicate images - 25 non-photographs = 868 retained. Every decision is in `data/processed/04_plantdoc_cleaning_log.csv` with its stage, reason and reviewer. The log has 117 decision rows over 116 unique images because the representative of `PD-010` has both a duplicate-stage decision (retain) and a non-photo-stage decision (exclude); the final decision is exclude.

**Open issue: near-duplicates the rule missed.** The perceptual-hash rule (distance 4 or less) can miss copies that were cropped, rescaled or watermarked. A later check, not a systematic search, found 6 more pairs at distances 6 to 14 (5 confirmed by eye as the same source photo, 1 likely). They are listed in `data/processed/04_plantdoc_missed_duplicate_candidates.csv` and are still in the manifest and in the counts. Under the documented rule, 4 pairs would lose both copies (conflicting labels) and 2 would lose one copy. If all 6 are confirmed and resolved, the manifest falls from 868 to 858 images (10 images). Other missed pairs may exist. This is unresolved.

## Quality issues

- **Missing or unreadable files:** none; all 966 files open.
- **Size:** widths range from 115 to 6,000 px and heights from 69 to 6,000 px (medians 661 and 550). 65 images are under 224 px on one side, so they will need upscaling or will lose detail at the 224 x 224 model input.
- **Imbalance:** 52 (tomato mosaic virus) to 132 (tomato Septoria leaf spot) images per class after cleaning.
- **Exact duplicates:** 8 groups, 16 images. Six groups carry conflicting labels, 7 cross the original train/test boundary, and 5 do both. All copies of conflicting groups are excluded, and a crossing copy is removed before the closed test is scored.
- **Near-duplicates:** 49 perceptual-hash pairs at distance 4 or less: 42 at 0, 5 at 2, 2 at 4. They form 45 groups. 29 pairs carry different labels and 11 cross the original train/test boundary. The reviewed decisions are in `data/processed/04_plantdoc_duplicate_pairs.csv`.
- **Label noise:** the authors state that some images may be wrongly labeled, and that tomato bacterial spot and Septoria look alike. Some images show several leaves, a whole plant, or more than one disease, and some may show another crop. Batch 1 of the independent label review is complete (50 photos, agreement 84.0 percent, kappa 0.6721 before adjudication, with 8 disagreements adjudicated); the remaining photos toward the planned 200 stay open. See `docs/raw/09_label_batch1_status.md`.
- **Closed test:** the 71 retained images from the official test folder are never used for training, hyperparameters, thresholds or the color-versus-segmented setting. PlantDoc is scored once, at the end.

## Sensitive content

No personal data in the labels. Some photos show people's hands; some carry copyright watermarks (see License).

## Why it fits

Its uncontrolled photos cover all 10 shared classes and were collected separately from PlantVillage, so we can measure the lab-to-field gap.
