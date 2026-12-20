<div align="center">

![LeafShift prototype in light and dark mode](assets/prototype/leafshift_showcase.gif)

<img src="assets/leafshift_banner.png" alt="LeafShift" width="260">

**Tomato and potato leaf disease recognition from a leaf photo.**

**[▶ Try the live app](https://leafshift-prototype.onrender.com)** · **[Prototype code](https://github.com/arminn2206/leafshift-prototype)**

![How the prototype works](assets/prototype/leafshift_gallery.png)

Python • Jupyter • Reproducible data pipeline

![Python](https://img.shields.io/badge/Python-3.14-blue?logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-orange?logo=jupyter&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Status](https://img.shields.io/badge/Status-CNN%20validation%20complete-2f6b3c)

</div>

---

## 🔍 Overview

LeafShift takes a photo of a tomato or potato leaf and names the disease. It covers ten classes, eight for tomato and two for potato. Every answer comes with a confidence score. If the model is not sure, it says "uncertain, ask an agronomist". It does not give treatment advice.

Models learn from PlantVillage, a set of clean lab photos. PlantDoc, a set of field photos, stays closed until one final score at the end. That gap is the main question of the project: a model can look strong on lab photos and still fail on real field photos.

On the frozen lab validation split, the majority-class baseline scored macro-F1 0.0541 and a linear SVM on color and shape features scored 0.7263. Two ResNet18 neural networks then scored 0.9884 (original color photos) and 0.9706 (background-removed photos) on the same validation split, with the earlier script pair at 0.9818 and 0.9779 showing that the gap between the two variants is small and run-dependent. Both variants are reported, and neither was picked by a field score. The closed field test will be scored once at the end. This repository holds the data checks, the cleaned lists, the notebooks, the trained models, and all validation outputs and figures.

## 📋 Table of Contents

- [Overview](#-overview)
- [Live prototype](#-live-prototype)
- [Datasets](#-datasets)
- [Data quality](#-data-quality)
- [Results](#-results)
- [Team](#-team)
- [AI use](#-ai-use)
- [License](#-license)

---

## 📱 Live prototype

The app shown at the top of this page is live at **https://leafshift-prototype.onrender.com**, and its code (screen, backend, Docker setup) is in a separate repository, **[arminn2206/leafshift-prototype](https://github.com/arminn2206/leafshift-prototype)**. The models, data checks and results stay in this repository.

Take or upload a photo of one tomato or potato leaf. The app runs both trained ResNet18 models from [`models/`](models/), colour or segmented (automatic background removal with GrabCut). It shows the top 5 classes, flags results below the frozen confidence thresholds as uncertain, and draws a Grad-CAM heatmap of where the model looked.

- **Same model, same rules.** Same checkpoints, class list, photo preparation (Resize 256, CenterCrop 224) and thresholds as the notebooks. Grad-CAM matches [`src/12_gradcam_eval.py`](src/12_gradcam_eval.py).
- **Automatic updates.** [`.github/workflows/export-onnx.yml`](.github/workflows/export-onnx.yml) converts every new checkpoint in `models/` to ONNX with [`src/13_export_onnx.py`](src/13_export_onnx.py), publishes it to the `onnx-latest` release and redeploys the app.
- **Hosting.** Free Render tier. The app sleeps after 15 minutes without visitors, so the first request can take about a minute.
- **Showcase files.** All in [`assets/prototype/`](assets/prototype/): [GIF](assets/prototype/leafshift_showcase.gif), [video (MP4)](assets/prototype/leafshift_showcase.mp4), [light/dark split image](assets/prototype/leafshift_showcase_split.png) and [gallery](assets/prototype/leafshift_gallery.png), made from screenshots of the live app.
- **Limits.** Research prototype, laboratory-trained model, not a diagnosis. The model only knows the ten classes, so any photo (even a non-leaf) gets one of them; the uncertain flag is the only safeguard.

---

## 📦 Datasets

Both sets come from their original GitHub pages, not from Kaggle copies. The exact versions are written in [`data/source.txt`](data/source.txt), and the scripts check them.

| Class | PlantVillage raw | PlantVillage kept | PlantDoc raw | PlantDoc kept |
|---|---:|---:|---:|---:|
| Tomato healthy | 1,591 | 1,585 | 63 | 62 |
| Tomato bacterial spot | 2,127 | 2,127 | 110 | 101 |
| Tomato early blight | 1,000 | 1,000 | 88 | 73 |
| Tomato late blight | 1,909 | 1,901 | 111 | 100 |
| Tomato leaf mold | 952 | 952 | 91 | 87 |
| Tomato Septoria leaf spot | 1,771 | 1,771 | 151 | 132 |
| Tomato mosaic virus | 373 | 373 | 54 | 52 |
| Tomato yellow leaf curl virus | 5,357 | 5,357 | 76 | 68 |
| Potato early blight | 1,000 | 1,000 | 117 | 101 |
| Potato late blight | 1,000 | 1,000 | 105 | 92 |
| **Total** | **17,080** | **17,066** | **966** | **868** |

The official PlantDoc test folder has 85 photos before cleaning and 71 after. We keep it closed and use it only for the final score. Color and background-removed versions were both trained and are both reported as an experiment. Neither version will be picked because it did better on PlantDoc.

## 🧹 Data quality

**PlantVillage**

- We found 14 groups of exactly the same photo (28 photos: 8 in tomato late blight and 6 in tomato healthy). We kept one photo from each group and removed the other 14, leaving 17,066 photos.
- We checked 61 pairs of very similar photos by eye: 14 were the same file, 30 showed the same leaf, 9 may have shown the same leaf, and 8 were different leaves. The one pair with two different labels was kept apart.
- Photos of the same leaf stay in the same group, so a leaf never appears on both sides of the split. The list has 3,362 groups, or 3,364 counts when a group is used in two classes.
- Published leaf maps name 11,735 photos, plus one photo after a name change. Another 1,038 have a leaf number in the file name, 4,304 share a photo series, and 2 have no clear source.
- All 373 mosaic virus photos are in one group, so the class stays in training. It has no fair lab score. We show the gap for every other class and say that mosaic virus has no lab score.

**PlantDoc**

- 49 pairs of similar photos formed 45 groups. We removed 73 photos.
- We removed 25 photos that are not field photos: slides, title cards, a figure grid and a drawing. This leaves 868 photos, 797 outside the official test folder and 71 inside it.
- One photo was in both lists, so we removed it once.
- Six more pairs may be the same photo. We left them in the 868 and listed them as open work. If the cleaning rule were applied to them, 10 train photos would leave (858 kept, test 71 unchanged).

The full decisions are in the CSV files in [`data/processed/`](data/processed/). The reasons are in the [class mapping](docs/raw/01_class_mapping.md), the [Week 9 response](docs/raw/08_week9_response.md), the [CNN results note](docs/raw/10_cnn_results.md), and the [documentation audit](docs/raw/11_doc_consistency_audit.md). Executed CNN notebooks are in [`notebooks/`](notebooks/), trained checkpoints in [`models/`](models/), and validation outputs, figures, and Grad-CAM panels in [`output/`](output/).

## 📊 Results

| Measure | PlantVillage | PlantDoc |
|---|---:|---:|
| Photos in the ten classes | 17,080 | 966 |
| Removed by cleaning | 14 exact copies | 98 (73 copies and 25 non-photos) |
| Kept | **17,066** | **868** |
| Official test folder | not used | 85 raw, **71** kept |

The final set has 17,066 lab photos and 868 field photos. On the frozen validation split (13,734 train, 3,332 validation, seed 42), the majority-class baseline scored macro-F1 0.0541 and the linear SVM baseline scored 0.7263. The two ResNet18 CNNs scored 0.9884 (color) and 0.9706 (segmented) on validation in executed notebooks, with 30 and 79 errors out of 3,332 photos. Both beat the baseline by the project win rule (difference intervals exclude 0). The color-minus-segmented difference is 0.0178 with a leaf-group interval of [0.0105, 0.0258] for this checkpoint pair, while an earlier script pair showed no significant difference, so the gap is run-dependent and no winner is declared from validation alone. Grad-CAM diagnostics and frozen abstention thresholds (color 0.999750, segmented 0.998127) are saved with the outputs. The one-time closed field score (71 photos) is still to come. We do not use test labels to pick a model or a setting. Six possible duplicate pairs stay in the set, stated in the Week 9 response.

## 👥 Team

- **Emin Hadziabdic**, Data and Evaluation lead
- **Armin Memisevic**, ML and Prototyping lead
- **Muhammed Pasic**, Problem and Project lead

## 🤖 AI use

Claude (Anthropic's AI assistant) was used in parts of this project:

- **Planning and writing:** drafting the Week 3 team canvas, the literature matrix, the background-vs-label-noise note, the Week 7 four-answer sheet and the class mapping, and checking dataset counts, sources and duplicate checks.
- **Label review:** proposing label decisions for the first PlantDoc review batch. A team member checked every proposal against the images.
- **Prototype:** writing the app (screen and backend), the ONNX export script, the GitHub Action and the Grad-CAM export.

All AI output was checked against the data, the cited papers and the team's PyTorch models before it was used.

## 📄 License

- **Code:** MIT, see [LICENSE](LICENSE).
- **PlantVillage:** https://github.com/spMohanty/PlantVillage-Dataset. The GitHub page has no LICENSE file, but its dataset card (`README_HF.md`) says **CC BY-SA 3.0**. Dataset paper: Hughes and Salathé (2015), https://arxiv.org/abs/1511.08060. Benchmark paper: Mohanty, Hughes and Salathé (2016), https://doi.org/10.3389/fpls.2016.01419.
- **PlantDoc:** https://github.com/pratikkayal/PlantDoc-Dataset, **CC BY 4.0** (`LICENSE.txt`). Paper: Singh et al. (2020), https://doi.org/10.1145/3371158.3371196.
- **Backup:** Tomato leaf diseases, Mendeley Data, version 1, https://data.mendeley.com/datasets/93h9p62kg4/1, **CC BY 4.0**.
- **Photos:** the dataset folders are not in this repository. We keep paths, hashes, counts and decisions, not the images.
