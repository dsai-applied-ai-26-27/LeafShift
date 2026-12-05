<div align="center">

![LeafShift banner](assets/leafshift_banner.png)

# LeafShift

**Tomato and potato leaf disease recognition from a leaf photo.**

Python • Jupyter • Reproducible data pipeline

![Python](https://img.shields.io/badge/Python-3.14-blue?logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-orange?logo=jupyter&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Status](https://img.shields.io/badge/Status-Baselines%20complete-2f6b3c)

</div>

---

## 🔍 Overview

LeafShift takes a photo of a tomato or potato leaf and names the disease. It covers ten classes, eight for tomato and two for potato. Every answer comes with a confidence score. If the model is not sure, it says "uncertain, ask an agronomist". It does not give treatment advice.

Models learn from PlantVillage, a set of clean lab photos. PlantDoc, a set of field photos, stays closed until one final score at the end. That gap is the main question of the project: a model can look strong on lab photos and still fail on real field photos.

On the frozen lab validation split, the majority-class baseline scored macro-F1 0.0541 and a linear SVM on colour and shape features scored 0.7263. A neural network will be scored on the same validation split next, then once on the closed field test. This repository holds the data checks, the cleaned lists and the notebooks.

## 📋 Table of Contents

- [Overview](#-overview)
- [Datasets](#-datasets)
- [Data quality](#-data-quality)
- [Results](#-results)
- [Team](#-team)
- [License](#-license)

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

The official PlantDoc test folder has 85 photos before cleaning and 71 after. We keep it closed and use it only for the final score. Colour and background-removed versions will both be reported as an experiment when the neural network is trained. Neither version will be picked because it did better on PlantDoc.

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

The full decisions are in the CSV files in [`data/processed/`](data/processed/). The reasons are in the [class mapping](docs/raw/01_class_mapping.md) and the [Week 9 response](docs/raw/08_week9_response.md).

## 📊 Results

| Measure | PlantVillage | PlantDoc |
|---|---:|---:|
| Photos in the ten classes | 17,080 | 966 |
| Removed by cleaning | 14 exact copies | 98 (73 copies and 25 non-photos) |
| Kept | **17,066** | **868** |
| Official test folder | not used | 85 raw, **71** kept |

The final set has 17,066 lab photos and 868 field photos. On the frozen validation split (13,734 train, 3,332 validation, seed 42), the majority-class baseline scored macro-F1 0.0541 and the linear SVM baseline scored 0.7263. The neural network run and the one-time closed field score (71 photos) are still to come. We do not use test labels to pick a model or a setting. Six possible duplicate pairs stay in the set, stated in the Week 9 response.

## 👥 Team

- **Emin Hadziabdic**, Data and Evaluation lead
- **Armin Memisevic**, ML and Prototyping lead
- **Muhammed Pasic**, Problem and Project lead

## 📄 License

- **Code:** MIT, see [LICENSE](LICENSE).
- **PlantVillage:** https://github.com/spMohanty/PlantVillage-Dataset. The GitHub page has no LICENSE file, but its dataset card (`README_HF.md`) says **CC BY-SA 3.0**. Dataset paper: Hughes and Salathé (2015), https://arxiv.org/abs/1511.08060. Benchmark paper: Mohanty, Hughes and Salathé (2016), https://doi.org/10.3389/fpls.2016.01419.
- **PlantDoc:** https://github.com/pratikkayal/PlantDoc-Dataset, **CC BY 4.0** (`LICENSE.txt`). Paper: Singh et al. (2020), https://doi.org/10.1145/3371158.3371196.
- **Backup:** Tomato leaf diseases, Mendeley Data, version 1, https://data.mendeley.com/datasets/93h9p62kg4/1, **CC BY 4.0**.
- **Photos:** the dataset folders are not in this repository. We keep paths, hashes, counts and decisions, not the images.
